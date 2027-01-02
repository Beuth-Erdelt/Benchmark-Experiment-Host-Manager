# Benchmark: TPC-DS

<img src="https://raw.githubusercontent.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/master/docs/workflow-sketch-simple.png"/>

TPC-DS does allow scaling data generation and ingestion, and scaling the benchmarking driver.
Scale-out can simulate distributed clients for the loading test and the throughput test [2].

This example shows how to benchmark 99 reading queries Q1-Q99 derived from TPC-DS in PostgreSQL.

> The query file is derived from the TPC-DS and as such is not comparable to published TPC-DS results, as the query file results do not comply with the TPC-DS Specification.

The queries are adapted, because
* MySQL and MariaDB do not have a FULL OUTER JOIN (Q51, Q97, ...)
* MySQL and MariaDB do CASTing to INTEGER differently
* column names may differ if AS is not used
* MariaDB does not know GROUPING
* the DBMS do not sort in the same way when NULL comes into play

See [query file](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/experiments/tpcds/queries-tpcds.config) for all details.

The schema of
* MonetDB: sets primary keys and foreign key constraints after import and no other indexes
* MySQL: sets primary keys before import, all foreign key constraints and indexes on foreign keys of fact tables and customer table after import
* MariaDB: sets primary keys before import, all foreign key constraints and indexes on foreign keys of fact tables and customer table after import
* PostgreSQL: sets primary keys before import, all foreign key constraints and indexes on foreign keys of fact tables and customer table after import




**The results are not official benchmark results.
Exact performance depends on a number of parameters.
You may get different results.
These examples are solely to illustrate how to use bexhoma and show the result evaluation.**

For a comparison of multiple DBMS (PostgreSQL, MonetDB, MySQL, MariaDB) see [TestCases.md](TestCases.md#tpc-ds).

1. Official TPC-DS benchmark - http://www.tpc.org/tpcds
1. A Cloud-Native Adoption of Classical DBMS Performance Benchmarks and Tools: https://doi.org/10.1007/978-3-031-68031-1_9

## Perform Benchmark - Power Test

You will have to change the node selectors there (to names of nodes, that exist in your cluster - or to leave out the corresponding parameters):
```bash
BEXHOMA_NODE_SUT="cl-worker36"
BEXHOMA_NODE_LOAD="cl-worker38"
BEXHOMA_NODE_BENCHMARK="cl-worker38"
LOG_DIR="./logs_tests"
BEXHOMA_MS=10
BEXHOMA_STORAGE_CLASS="nvme"

mkdir -p $LOG_DIR
```

The experiment is run with the [tpcds file](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/tpcds.py).

Example:
```bash
bexhoma tpcds \
  -dbms PostgreSQL \
  -sf 1 \
  -nlp 8 \
  -nlt 8 \
  -xii -xic -xis \
  -xdt \
  -ms $BEXHOMA_MS \
  -t 1200 \
  -lr 64Gi \
  -rr 64Gi \
  -rss 50Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  --set deployment[bexhoma-deployment-postgres].container[dbms].random_page_cost=1.1 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].effective_io_concurrency=200 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].io_method=io_uring \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_parallel_workers_per_gather=2 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_parallel_workers=4 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_worker_processes=6 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].shared_buffers=20GB \
  --set deployment[bexhoma-deployment-postgres].container[dbms].effective_cache_size=48GB \
  --set deployment[bexhoma-deployment-postgres].container[dbms].work_mem=1GB \
  --set deployment[bexhoma-deployment-postgres].container[dbms].maintenance_work_mem=2GB \
  run &>$LOG_DIR/docs_tpcds_postgresql.log
```

This
* starts a clean instance of PostgreSQL
  * fixed 64 Gi RAM (request `-rr` and limit `-lr`)
  * data directory inside a Docker container
* creates TPC-DS schema in the database
* starts 8 loader pods (`-nlp`)
  * with a data generator (init) container each
    * generating a portion of TPC-DS data of scaling factor 1 (`-sf`)
    * storing the data in a distributed filesystem (shared disk)
    * if data is already present: do nothing
  * with a loading container each
    * importing TPC-DS data from the distributed filesystem
    * `-nlt 8` is ignored: the TPC-DS loaders use one connection per pod, and bexhoma says so in the log
* creates constraints (`-xic`) and indexes (`-xii`) and updates table statistics (`-xis`) after ingestion
* runs 1 stream of TPC-DS queries
  * data transfer is also measured (`-xdt`)
* shows a summary


### Status

You can watch the status while benchmark is running via `bexhoma status`

```bash
Dashboard: Running
Cluster Prometheus: Running
Message Queue: Running
Data directory: Running
Result directory: Running
+------------------+--------------+--------------+---------------+
| 1706255897       | sut          |   loaded [s] | loading       |
+==================+==============+==============+===============+
| MonetDB-BHT-8    | (1. Running) |       253.23 |               |
+------------------+--------------+--------------+---------------+
| MySQL-BHT-8-8    | (1. Running) |         0.61 | (8 Succeeded) |
+------------------+--------------+--------------+---------------+
| PostgreSQL-BHT-8 | (1. Running) |       219.08 |               |
+------------------+--------------+--------------+---------------+
```

The code `1706255897` is the unique identifier of the experiment.
You can find the number also in the output of `tpcds.py`.

### Cleanup

The script is supposed to clean up and remove everything from the cluster that is related to the experiment after finishing.
If something goes wrong, you can also clean up manually with `bexperiment stop` (removes everything) or `bexperiment stop -e 1706255897` (removes everything that is related to experiment `1706255897`).

## Evaluate Results

At the end of a benchmark you will see a summary like

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpcds_postgresql_summary.md" target="_blank" rel="noopener">docs_tpcds_postgresql.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-DS Queries SF=1
* Type: tpcds
* Duration: 644s 
* Code: 1797107283
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1200.
  * Data transfer volume per query is also measured.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.14.0.
  * Experiment is limited to DBMS ['PostgreSQL'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database uses ephemeral storage of size 50Gi.
  * Loading is tested with [8] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * Deployment parameter overrides: [({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'random_page_cost', 'target': 'container'}, '1.1'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'effective_io_concurrency', 'target': 'container'}, '200'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'io_method', 'target': 'container'}, 'io_uring'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_parallel_workers_per_gather', 'target': 'container'}, '2'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_parallel_workers', 'target': 'container'}, '4'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_worker_processes', 'target': 'container'}, '6'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'shared_buffers', 'target': 'container'}, '20GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'effective_cache_size', 'target': 'container'}, '48GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'work_mem', 'target': 'container'}, '1GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'maintenance_work_mem', 'target': 'container'}, '2GB')].
  * SUT requests 4 CPU and 64Gi RAM. RAM limit is 64Gi.

### Connections
* postgresql-1-1-1-1-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:840231
  * datadisk:5791
  * volume_size:1.8T
  * volume_used:821G
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=6', '-c', 'max_parallel_workers=4', '-c', 'max_parallel_workers_per_gather=2', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=20GB', '-c', 'effective_cache_size=48GB', '-c', 'work_mem=1GB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'random_page_cost=1.1', '-c', 'effective_io_concurrency=200', '-c', 'io_method=io_uring']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1797107283

### Ingestion
* PostgreSQL-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1797107283-79f8ff6cc6-c2h9s: 0

### Workflow

#### Actual

* DBMS PostgreSQL-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS PostgreSQL-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| PostgreSQL-1-1 |                1 |    1 |      107.00 |           3.00 |            1.00 |         55.00 |           38.00 |              8 |         0 |             | None           |             0 | False         |               33.64 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        162 |            0.33 |            11072.27 |           2200.00 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        162 |            0.33 |            11072.27 |           2200.00 |          -1 |

#### Query Completion per Phase

| phase            |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:-----------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| postgresql-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   postgresql-1-1-1-1-1 |
|:--------------|-----------------------:|
| TPC-DS Q1     |                 105.46 |
| TPC-DS Q2     |                 365.69 |
| TPC-DS Q3     |                  99.24 |
| TPC-DS Q4     |                6412.76 |
| TPC-DS Q5     |                 451.62 |
| TPC-DS Q6     |               52393.44 |
| TPC-DS Q7     |                 316.95 |
| TPC-DS Q8     |                  47.80 |
| TPC-DS Q9     |                1872.76 |
| TPC-DS Q10    |                 872.39 |
| TPC-DS Q11    |                3085.63 |
| TPC-DS Q12    |                  54.71 |
| TPC-DS Q13    |                 498.60 |
| TPC-DS Q14a+b |                2805.68 |
| TPC-DS Q15    |                 111.96 |
| TPC-DS Q16    |                 201.15 |
| TPC-DS Q17    |                 259.62 |
| TPC-DS Q18    |                 331.78 |
| TPC-DS Q19    |                 127.97 |
| TPC-DS Q20    |                  86.25 |
| TPC-DS Q21    |                 236.50 |
| TPC-DS Q22    |                2697.66 |
| TPC-DS Q23a+b |                3131.27 |
| TPC-DS Q24a+b |                 295.37 |
| TPC-DS Q25    |                 241.30 |
| TPC-DS Q26    |                 188.37 |
| TPC-DS Q27    |                 316.97 |
| TPC-DS Q28    |                1864.14 |
| TPC-DS Q29    |                 289.95 |
| TPC-DS Q30    |                7519.81 |
| TPC-DS Q31    |                1620.76 |
| TPC-DS Q32    |                 184.65 |
| TPC-DS Q33    |                 450.94 |
| TPC-DS Q34    |                  19.76 |
| TPC-DS Q35    |                1061.51 |
| TPC-DS Q36    |                 262.44 |
| TPC-DS Q37    |                 281.53 |
| TPC-DS Q38    |                 841.39 |
| TPC-DS Q39a+b |                2668.64 |
| TPC-DS Q40    |                 107.60 |
| TPC-DS Q41    |                 770.95 |
| TPC-DS Q42    |                  90.26 |
| TPC-DS Q43    |                 196.03 |
| TPC-DS Q44    |                   2.27 |
| TPC-DS Q45    |                  69.38 |
| TPC-DS Q46    |                  26.23 |
| TPC-DS Q47    |                1218.15 |
| TPC-DS Q48    |                 461.76 |
| TPC-DS Q49    |                 409.10 |
| TPC-DS Q50    |                 306.16 |
| TPC-DS Q51    |                 690.97 |
| TPC-DS Q52    |                  87.79 |
| TPC-DS Q53    |                 106.82 |
| TPC-DS Q54    |                  64.68 |
| TPC-DS Q55    |                  87.80 |
| TPC-DS Q56    |                 308.27 |
| TPC-DS Q57    |                 771.70 |
| TPC-DS Q58    |                 296.81 |
| TPC-DS Q59    |                 690.26 |
| TPC-DS Q60    |                 536.62 |
| TPC-DS Q61    |                 108.58 |
| TPC-DS Q62    |                  86.43 |
| TPC-DS Q63    |                 115.90 |
| TPC-DS Q64    |                 590.96 |
| TPC-DS Q65    |                 526.94 |
| TPC-DS Q66    |                 158.62 |
| TPC-DS Q67    |                2520.34 |
| TPC-DS Q68    |                  31.71 |
| TPC-DS Q69    |                 300.34 |
| TPC-DS Q70    |                 348.13 |
| TPC-DS Q71    |                 264.93 |
| TPC-DS Q72    |                 792.34 |
| TPC-DS Q73    |                  22.38 |
| TPC-DS Q74    |                 837.24 |
| TPC-DS Q75    |                 560.34 |
| TPC-DS Q76    |                 194.86 |
| TPC-DS Q77    |                 343.84 |
| TPC-DS Q78    |                1412.69 |
| TPC-DS Q79    |                 177.09 |
| TPC-DS Q80    |                 364.45 |
| TPC-DS Q81    |               35956.20 |
| TPC-DS Q82    |                 367.97 |
| TPC-DS Q83    |                  65.47 |
| TPC-DS Q84    |                 118.38 |
| TPC-DS Q85    |                 631.72 |
| TPC-DS Q86    |                 304.30 |
| TPC-DS Q87    |                1102.79 |
| TPC-DS Q88    |                2020.39 |
| TPC-DS Q89    |                 108.66 |
| TPC-DS Q90    |                  99.39 |
| TPC-DS Q91    |                  94.42 |
| TPC-DS Q92    |                  57.08 |
| TPC-DS Q93    |                 255.12 |
| TPC-DS Q94    |                 132.07 |
| TPC-DS Q95    |                2537.85 |
| TPC-DS Q96    |                  95.31 |
| TPC-DS Q97    |                 342.78 |
| TPC-DS Q98    |                 142.85 |
| TPC-DS Q99    |                 165.56 |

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

This gives a survey about the errors and warnings (result set mismatch) and the latencies of execution per query.
Moreover the loading times (schema creation, ingestion and indexing), the geometric mean of query times and the TPC-DS metrics power and throughput are reported. These metrics [use different times](Concepts.md#times-behind-geo-times-powersize-and-throughputsize).
The results are not official TPC-DS results.
The data maintenance functions are not included.

To see the summary again you can simply call `bexhoma summary -e 1750150367` with the experiment code.

For a more detailed query-wise evaluation you can call `dbmsbenchmarker read -r ~/benchmarks/1750150367 -e yes`.
This replaces the reduced evaluation built by Bexhoma (`-e basic`) by the full one, with statistics per query and a report.

To inspect result sets you can call `python evaluate.py -r ~/benchmarks/ -e 1750150367 -q 4 resultsets` (here: for query 4).

To compare result sets you can call `dbmsinspect -r ~/benchmarks -c 1750150367 -q 4` (here: for query 4).
This shows the differences in result sets only.


### Detailed Evaluation

Results are transformed into pandas DataFrames and can be inspected in more detail.
Detailed evaluations can be done using DBMSBenchmarker
* [Dashboard](https://dbmsbenchmarker.readthedocs.io/en/latest/Dashboard.html)
* [Jupyter Notebooks](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/notebooks/)

You can connect to an evaluation server in the cluster by `bexhoma dashboard`.
This forwards ports, so you have
* a DBMSBenchmarker dashboard in browser at http://localhost:8050
* a Jupyter notebook server at http://localhost:8888 containing the example notebooks

You can connect to a local evaluation server by `bexhoma localdashboard`.
This forwards ports, so you have
* a DBMSBenchmarker dashboard in browser at http://localhost:8050

You can connect to a local jupyter server by `bexhoma jupyter`.
This forwards ports, so you have
* a Jupyter notebook server at http://localhost:8888 containing the example notebooks


## Adjust Parameters

The script supports
* exact repetitions for statistical confidence
* variations to scan a large parameters space
* combine results for easy evaluation

There are various ways to change parameters.

### Manifests

The YAML manifests for the components can be found in https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/k8s

### SQL Scrips

The SQL scripts for pre and post ingestion can be found in https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/experiments/tpcds

### Dockerfiles

The Dockerfiles for the components can be found in https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/tpcds

### Command line

You maybe want to adjust some of the parameters that are set in the file: `python tpcds.py -h`

Each query client runs the full query stream in one pod, so there is no split of one client over pods and threads: more parallel clients come from `-ne`. `-nbp` and `-nbt`, which the other benchmarks use for that split, are refused here.

```bash
usage: tpcds.py [-h] [-aws] [-db] [-sl] [-ss] [-ks {auto,yes,no}]
                [-xld {durable,relaxed,unsafe}] [-ar] [-cx CONTEXT]
                [-e EXPERIMENT] [-m] [-ma] [-mc] [-mm MONITORING_METRICS]
                [-ms MAX_SUT] [-mse MAX_SUT_EXPERIMENT]
                [-et EXPERIMENT_TIMEOUT] [-ff] [-nff] [-lt LOADING_TIMEOUT]
                [-lit LOADING_IDLE_TIMEOUT] [-spt SUT_PENDING_TIMEOUT]
                [-nc NUM_CONFIG] [-ne NUM_QUERY_EXECUTORS] [-nw NUM_WORKER]
                [-nwr NUM_WORKER_REPLICAS] [-nws NUM_WORKER_SHARDS]
                [-xddl DDL_PARAMETERS] [-nlp NUM_LOADING_PODS]
                [-nlt NUM_LOADING_THREADS] [-sf SCALING_FACTOR] [-t TIMEOUT]
                [-lr LIMIT_RAM] [-lc LIMIT_CPU] [-rr REQUEST_RAM]
                [-rc REQUEST_CPU] [-rct REQUEST_CPU_TYPE] [-rg REQUEST_GPU]
                [-rgt REQUEST_GPU_TYPE] [-rst REQUEST_STORAGE_TYPE]
                [-rss REQUEST_STORAGE_SIZE] [-rsr] [-rsrp]
                [-ros REQUEST_OBJECT_STORE] [-rnn [REQUEST_NODE_NAME]]
                [-rnl [REQUEST_NODE_LOADING]]
                [-rnb [REQUEST_NODE_BENCHMARKING]]
                [-rnp [REQUEST_NODE_POOLING]] [-rnw [REQUEST_NODE_WORKER]]
                [-mtn MULTI_TENANT_NUM] [-mtb MULTI_TENANT_BY] [-mtv] [-rp]
                [-ex EXPORT] [--set SETS]
                [-dbms [{PostgreSQL,MySQL,MariaDB,MariaDBCS,MonetDB,ClickHouse,ClickHouseS3,ClickHouseCluster,ClickHouseKeeper,StarRocks,StarRocksS3,StarRocksCluster,StarRocksClusterS3,Doris,DorisCluster,Trino,DB2} ...]]
                [-xlit LIMIT_IMPORT_TABLE] [-xdt] [-xqr NUM_RUN]
                [-xmt MAX_TIME] [-xnls NUM_LOADING_SPLIT] [-xii] [-xic] [-xis]
                [-xcol] [-xrcp] [-xrd] [-xshq] [-xaq ACTIVE_QUERIES] [-xve]
                [-xse] [-xrw RECONNECT_WAIT]
                {profiling,run,start,load,empty,summary}

Run TPC-DS benchmark queries against a DBMS in Kubernetes. Data is generated
on a shared distributed filesystem and loaded in parallel. Supports optional
index, constraint, and statistics creation; multi-stream query ordering.

positional arguments:
  {profiling,run,start,load,empty,summary}
                        experiment phase: profile import, run queries, start
                        SUT only, load data, empty tables, or summarize
                        results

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
  -sf SCALING_FACTOR, --scaling-factor SCALING_FACTOR
                        scaling factor controlling dataset size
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
  -dbms [{PostgreSQL,MySQL,MariaDB,MariaDBCS,MonetDB,ClickHouse,ClickHouseS3,ClickHouseCluster,ClickHouseKeeper,StarRocks,StarRocksS3,StarRocksCluster,StarRocksClusterS3,Doris,DorisCluster,Trino,DB2} ...], --dbms [{PostgreSQL,MySQL,MariaDB,MariaDBCS,MonetDB,ClickHouse,ClickHouseS3,ClickHouseCluster,ClickHouseKeeper,StarRocks,StarRocksS3,StarRocksCluster,StarRocksClusterS3,Doris,DorisCluster,Trino,DB2} ...]
                        one or more DBMS engines to test
  -xlit LIMIT_IMPORT_TABLE, --xlimit-import-table LIMIT_IMPORT_TABLE
                        import only this table (useful for partial re-loads)
  -xdt, --xdata-transfer
                        also measure data transfer volume per query
  -xqr NUM_RUN, --xnum-query-runs NUM_RUN
                        number of times to repeat each query
  -xmt MAX_TIME, --xmax-time MAX_TIME
                        limit in seconds for all runs of a query together, per
                        connection: the run in progress is stopped and the
                        remaining runs are skipped (-t limits a single run;
                        default 0: no limit)
  -xnls NUM_LOADING_SPLIT, --xnum-loading-split NUM_LOADING_SPLIT
                        number of parallel loader batches (total loaders ÷
                        this = batch size)
  -xii, --xinit-indexes
                        create indexes on all tables after loading
  -xic, --xinit-constraints
                        add primary-key and foreign-key constraints after
                        loading
  -xis, --xinit-statistics
                        run ANALYZE / UPDATE STATISTICS after loading
  -xcol, --xinit-columns
                        use columnar storage (Citus only)
  -xrcp, --xrecreate-parameter
                        regenerate random query parameters for each stream
  -xrd, --xrecreate-data
                        generate the raw data again although it exists on the
                        shared data volume, e.g. to measure the data generator
                        (-mc); the new files replace the old ones atomically,
                        so a loader of a parallel configuration keeps reading
                        complete files
  -xshq, --xshuffle-queries
                        shuffle query execution order independently per stream
  -xaq ACTIVE_QUERIES, --xactive-queries ACTIVE_QUERIES
                        comma-separated 1-based query numbers to run, e.g.
                        3,5,6,7 (all other queries are set inactive in the
                        query config uploaded to the cluster; unset = run all
                        queries as defined in the query config file)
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

## Monitoring

[Monitoring](Monitoring.md) can be activated for DBMS only (`-m`) or for all components (`-mc`).

Example:
```bash
bexhoma tpcds \
  -dbms PostgreSQL \
  -sf 3 \
  -nlp 8 \
  -nlt 8 \
  -xii -xic -xis \
  -xdt \
  -m \
  -ms $BEXHOMA_MS \
  -t 1200 \
  -lr 64Gi \
  -rr 64Gi \
  -rss 50Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  --set deployment[bexhoma-deployment-postgres].container[dbms].random_page_cost=1.1 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].effective_io_concurrency=200 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].io_method=io_uring \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_parallel_workers_per_gather=2 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_parallel_workers=4 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_worker_processes=6 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].shared_buffers=20GB \
  --set deployment[bexhoma-deployment-postgres].container[dbms].effective_cache_size=48GB \
  --set deployment[bexhoma-deployment-postgres].container[dbms].work_mem=1GB \
  --set deployment[bexhoma-deployment-postgres].container[dbms].maintenance_work_mem=2GB \
  run &>$LOG_DIR/docs_tpcds_postgresql_monitoring.log
```

If monitoring is activated, the summary also contains a section like this:

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpcds_postgresql_monitoring_summary.md" target="_blank" rel="noopener">docs_tpcds_postgresql_monitoring.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-DS Queries SF=3
* Type: tpcds
* Duration: 1388s 
* Code: 1796915342
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=3) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1200.
  * Data transfer volume per query is also measured.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.6.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Experiment is limited to DBMS ['PostgreSQL'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database uses ephemeral storage of size 50Gi.
  * Loading is tested with [8] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Deployment parameter overrides: [({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'random_page_cost', 'target': 'container'}, '1.1'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'effective_io_concurrency', 'target': 'container'}, '200'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'io_method', 'target': 'container'}, 'io_uring'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_parallel_workers_per_gather', 'target': 'container'}, '2'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_parallel_workers', 'target': 'container'}, '4'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_worker_processes', 'target': 'container'}, '6'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'shared_buffers', 'target': 'container'}, '20GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'effective_cache_size', 'target': 'container'}, '48GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'work_mem', 'target': 'container'}, '1GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'maintenance_work_mem', 'target': 'container'}, '2GB')].
  * SUT requests 4 CPU and 64Gi RAM. RAM limit is 64Gi.

### Connections
* postgresql-1-1-1-1-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1125712
  * datadisk:14225
  * volume_size:1.8T
  * volume_used:1.1T
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=6', '-c', 'max_parallel_workers=4', '-c', 'max_parallel_workers_per_gather=2', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=20GB', '-c', 'effective_cache_size=48GB', '-c', 'work_mem=1GB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'random_page_cost=1.1', '-c', 'effective_io_concurrency=200', '-c', 'io_method=io_uring']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796915342

### Ingestion
* PostgreSQL-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1796915342-657dfc69d8-p7ccf: 0

### Workflow

#### Actual

* DBMS PostgreSQL-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS PostgreSQL-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| PostgreSQL-1-1 |                1 |    3 |      221.00 |           3.00 |            1.00 |        127.00 |           79.00 |              8 |         0 |             | None           |             0 | False         |               48.87 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               99 |                  99 |        843 |            0.92 |            11854.83 |           1268.33 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               99 |                  99 |        843 |            0.92 |            11854.83 |           1268.33 |          -1 |

#### Query Completion per Phase

| phase            |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:-----------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| postgresql-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   postgresql-1-1-1-1-1 |
|:--------------|-----------------------:|
| TPC-DS Q1     |                 173.57 |
| TPC-DS Q2     |                 869.14 |
| TPC-DS Q3     |                 534.50 |
| TPC-DS Q4     |               17259.99 |
| TPC-DS Q5     |                2129.56 |
| TPC-DS Q6     |              213810.77 |
| TPC-DS Q7     |                 668.55 |
| TPC-DS Q8     |                 129.84 |
| TPC-DS Q9     |                3814.35 |
| TPC-DS Q10    |                1411.46 |
| TPC-DS Q11    |               12628.88 |
| TPC-DS Q12    |                 151.40 |
| TPC-DS Q13    |                1286.35 |
| TPC-DS Q14a+b |                9994.27 |
| TPC-DS Q15    |                 320.18 |
| TPC-DS Q16    |                 477.03 |
| TPC-DS Q17    |                 801.27 |
| TPC-DS Q18    |                 734.84 |
| TPC-DS Q19    |                 458.32 |
| TPC-DS Q20    |                 303.32 |
| TPC-DS Q21    |                 662.18 |
| TPC-DS Q22    |                8163.77 |
| TPC-DS Q23a+b |               15456.35 |
| TPC-DS Q24a+b |                1659.51 |
| TPC-DS Q25    |                 775.03 |
| TPC-DS Q26    |                 526.59 |
| TPC-DS Q27    |                 647.96 |
| TPC-DS Q28    |                2836.60 |
| TPC-DS Q29    |                 793.75 |
| TPC-DS Q30    |               91234.32 |
| TPC-DS Q31    |                4610.12 |
| TPC-DS Q32    |                 537.88 |
| TPC-DS Q33    |                 787.67 |
| TPC-DS Q34    |                  40.20 |
| TPC-DS Q35    |                1703.72 |
| TPC-DS Q36    |                1087.60 |
| TPC-DS Q37    |                 909.61 |
| TPC-DS Q38    |                3832.28 |
| TPC-DS Q39a+b |                6169.75 |
| TPC-DS Q40    |                 298.34 |
| TPC-DS Q41    |                2995.52 |
| TPC-DS Q42    |                 288.72 |
| TPC-DS Q43    |                 692.86 |
| TPC-DS Q44    |                   2.75 |
| TPC-DS Q45    |                 164.24 |
| TPC-DS Q46    |                  59.16 |
| TPC-DS Q47    |                4234.76 |
| TPC-DS Q48    |                1200.54 |
| TPC-DS Q49    |                1318.51 |
| TPC-DS Q50    |                1553.02 |
| TPC-DS Q51    |                2445.72 |
| TPC-DS Q52    |                 324.86 |
| TPC-DS Q53    |                 503.41 |
| TPC-DS Q54    |                  72.91 |
| TPC-DS Q55    |                 341.58 |
| TPC-DS Q56    |                 740.87 |
| TPC-DS Q57    |                2196.54 |
| TPC-DS Q58    |                 971.74 |
| TPC-DS Q59    |                1532.71 |
| TPC-DS Q60    |                 919.61 |
| TPC-DS Q61    |                 128.09 |
| TPC-DS Q62    |                 292.95 |
| TPC-DS Q63    |                 371.44 |
| TPC-DS Q64    |                1211.51 |
| TPC-DS Q65    |                1818.65 |
| TPC-DS Q66    |                 633.07 |
| TPC-DS Q67    |               10941.32 |
| TPC-DS Q68    |                  76.44 |
| TPC-DS Q69    |                 827.75 |
| TPC-DS Q70    |                1201.79 |
| TPC-DS Q71    |                 814.69 |
| TPC-DS Q72    |                2912.53 |
| TPC-DS Q73    |                  42.27 |
| TPC-DS Q74    |                2854.34 |
| TPC-DS Q75    |                3555.59 |
| TPC-DS Q76    |                 601.78 |
| TPC-DS Q77    |                 732.62 |
| TPC-DS Q78    |                4649.99 |
| TPC-DS Q79    |                 588.85 |
| TPC-DS Q80    |                 898.87 |
| TPC-DS Q81    |              345122.73 |
| TPC-DS Q82    |                1062.64 |
| TPC-DS Q83    |                 140.17 |
| TPC-DS Q84    |                  93.68 |
| TPC-DS Q85    |                 435.71 |
| TPC-DS Q86    |                 261.25 |
| TPC-DS Q87    |                2506.51 |
| TPC-DS Q88    |                3270.77 |
| TPC-DS Q89    |                 486.65 |
| TPC-DS Q90    |                 429.98 |
| TPC-DS Q91    |                 140.44 |
| TPC-DS Q92    |                 154.02 |
| TPC-DS Q93    |                 695.96 |
| TPC-DS Q94    |                 340.29 |
| TPC-DS Q95    |                7414.24 |
| TPC-DS Q96    |                 269.18 |
| TPC-DS Q97    |                1062.18 |
| TPC-DS Q98    |                 401.44 |
| TPC-DS Q99    |                 566.78 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| postgresql-1-1-1-1 |       272.00 |      2.39 |           7.19 |                 13.42 |

### Benchmarking phase: SUT deployment

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| postgresql-1-1-1-1 |       978.74 |      2.00 |           7.56 |                 14.65 |

### Missing Monitoring Metrics
* CPU Throttling Rate [s/s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-loading.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-loading.log, expected: series exists only while non-zero)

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
* TEST passed: All expected metrics present (32 metric files)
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

This gives a survey about CPU (in CPU seconds) and RAM usage (in Gb) during loading and execution of the benchmark.
Metrics are fetched every 30 seconds, so a short phase has few samples.


## Resources of the Clients

[Example: Resources of the Clients](Example-Clients.md#tpc-ds) shows the CPU and RAM of the clients of TPC-DS.

## Perform Benchmark - Throughput Test

The experiment is run with the [tpcds file](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/tpcds.py).

Example:
```bash
bexhoma tpcds \
  -dbms PostgreSQL \
  -sf 1 \
  -nc 1 \
  -ne 1,2 \
  -nlp 8 \
  -nlt 8 \
  -xii -xic -xis \
  -xdt \
  -ms $BEXHOMA_MS \
  -t 1200 \
  -lr 64Gi \
  -rr 64Gi \
  -rss 50Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  --set deployment[bexhoma-deployment-postgres].container[dbms].random_page_cost=1.1 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].effective_io_concurrency=200 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].io_method=io_uring \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_parallel_workers_per_gather=2 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_parallel_workers=4 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_worker_processes=6 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].shared_buffers=20GB \
  --set deployment[bexhoma-deployment-postgres].container[dbms].effective_cache_size=48GB \
  --set deployment[bexhoma-deployment-postgres].container[dbms].work_mem=1GB \
  --set deployment[bexhoma-deployment-postgres].container[dbms].maintenance_work_mem=2GB \
  run &>$LOG_DIR/docs_tpcds_postgresql_throughput.log
```

This runs 3 streams (`-ne`), the first one as a single stream and the following 2 in parallel.

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpcds_postgresql_throughput_summary.md" target="_blank" rel="noopener">docs_tpcds_postgresql_throughput.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-DS Queries SF=1
* Type: tpcds
* Duration: 863s 
* Code: 1796916796
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1200.
  * Data transfer volume per query is also measured.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.6.
  * Experiment is limited to DBMS ['PostgreSQL'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database uses ephemeral storage of size 50Gi.
  * Loading is tested with [8] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1, 2] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * Deployment parameter overrides: [({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'random_page_cost', 'target': 'container'}, '1.1'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'effective_io_concurrency', 'target': 'container'}, '200'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'io_method', 'target': 'container'}, 'io_uring'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_parallel_workers_per_gather', 'target': 'container'}, '2'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_parallel_workers', 'target': 'container'}, '4'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_worker_processes', 'target': 'container'}, '6'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'shared_buffers', 'target': 'container'}, '20GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'effective_cache_size', 'target': 'container'}, '48GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'work_mem', 'target': 'container'}, '1GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'maintenance_work_mem', 'target': 'container'}, '2GB')].
  * SUT requests 4 CPU and 64Gi RAM. RAM limit is 64Gi.

### Connections
* postgresql-1-1-1-1-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1130624
  * datadisk:5790
  * volume_size:1.8T
  * volume_used:1.1T
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=6', '-c', 'max_parallel_workers=4', '-c', 'max_parallel_workers_per_gather=2', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=20GB', '-c', 'effective_cache_size=48GB', '-c', 'work_mem=1GB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'random_page_cost=1.1', '-c', 'effective_io_concurrency=200', '-c', 'io_method=io_uring']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796916796
* postgresql-1-1-2-1-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1135858
  * datadisk:5790
  * volume_size:1.8T
  * volume_used:1.1T
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=6', '-c', 'max_parallel_workers=4', '-c', 'max_parallel_workers_per_gather=2', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=20GB', '-c', 'effective_cache_size=48GB', '-c', 'work_mem=1GB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'random_page_cost=1.1', '-c', 'effective_io_concurrency=200', '-c', 'io_method=io_uring']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796916796
* postgresql-1-1-2-1-2 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1135858
  * datadisk:5790
  * volume_size:1.8T
  * volume_used:1.1T
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=6', '-c', 'max_parallel_workers=4', '-c', 'max_parallel_workers_per_gather=2', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=20GB', '-c', 'effective_cache_size=48GB', '-c', 'work_mem=1GB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'random_page_cost=1.1', '-c', 'effective_io_concurrency=200', '-c', 'io_method=io_uring']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796916796

### Ingestion
* PostgreSQL-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1796916796-5996bdffcc-dtdk9: 0

### Workflow

#### Actual

* DBMS PostgreSQL-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS PostgreSQL-1 - Experiment 1 Client 2: tpcds (2 pods)

#### Planned

* DBMS PostgreSQL-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS PostgreSQL-1 - Experiment 1 Client 2: tpcds (2 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| PostgreSQL-1-1 |                1 |    1 |      100.00 |           3.00 |            1.00 |         44.00 |           44.00 |              8 |         0 |             | None           |             0 | False         |               36.00 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        173 |            0.36 |            10170.05 |           2060.12 |          -1 |
| postgresql-1-1-2-1-1 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       1 | 1.00 |               99 |                  99 |        186 |            0.38 |             9612.58 |           1916.13 |          -1 |
| postgresql-1-1-2-1-2 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       2 | 1.00 |               99 |                  99 |        180 |            0.39 |             9483.93 |           1980.00 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        173 |            0.36 |            10170.05 |           2060.12 |          -1 |
| postgresql-1-1-2 | postgresql-1-1-2 |                1 |        2 |               1 |           2 | 1.00 |              198 |                 198 |        186 |            0.39 |             9548.04 |           3832.26 |          -1 |

#### Query Completion per Phase

| phase            |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:-----------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| postgresql-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |
| postgresql-1-1-2 |      2 | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   postgresql-1-1-1-1-1 |   postgresql-1-1-2-1-1 |   postgresql-1-1-2-1-2 |
|:--------------|-----------------------:|-----------------------:|-----------------------:|
| TPC-DS Q1     |                 131.58 |                 109.88 |                 105.44 |
| TPC-DS Q2     |                 448.14 |                 372.08 |                 370.74 |
| TPC-DS Q3     |                 125.46 |                 110.17 |                 142.97 |
| TPC-DS Q4     |                6243.46 |                6592.04 |                6322.34 |
| TPC-DS Q5     |                 541.37 |                 684.99 |                 527.29 |
| TPC-DS Q6     |               54431.97 |               60643.49 |               57001.60 |
| TPC-DS Q7     |                 369.16 |                 340.28 |                 429.52 |
| TPC-DS Q8     |                  51.79 |                  52.14 |                  64.85 |
| TPC-DS Q9     |                2097.26 |                2086.20 |                2126.95 |
| TPC-DS Q10    |                1176.44 |                 996.69 |                1018.54 |
| TPC-DS Q11    |                3489.55 |                3549.67 |                3514.59 |
| TPC-DS Q12    |                  58.94 |                  60.17 |                  60.04 |
| TPC-DS Q13    |                 554.71 |                 555.26 |                 565.58 |
| TPC-DS Q14a+b |                2427.45 |                3220.99 |                2460.74 |
| TPC-DS Q15    |                 107.05 |                 106.59 |                 111.71 |
| TPC-DS Q16    |                 215.59 |                 204.77 |                 220.26 |
| TPC-DS Q17    |                 284.12 |                 289.39 |                 293.50 |
| TPC-DS Q18    |                 373.88 |                 379.80 |                 378.57 |
| TPC-DS Q19    |                 140.64 |                 138.93 |                 211.37 |
| TPC-DS Q20    |                  88.84 |                 209.91 |                 108.37 |
| TPC-DS Q21    |                 263.00 |                 275.51 |                 272.03 |
| TPC-DS Q22    |                3119.78 |                3046.14 |                3123.97 |
| TPC-DS Q23a+b |                3458.52 |                3809.39 |                3733.69 |
| TPC-DS Q24a+b |                 614.02 |                 582.59 |                 543.80 |
| TPC-DS Q25    |                 277.90 |                 305.50 |                 292.88 |
| TPC-DS Q26    |                 228.30 |                 230.35 |                 221.38 |
| TPC-DS Q27    |                 337.20 |                 374.11 |                 397.23 |
| TPC-DS Q28    |                1714.22 |                1874.37 |                1765.52 |
| TPC-DS Q29    |                 293.64 |                 328.14 |                 332.35 |
| TPC-DS Q30    |                8593.14 |               10031.75 |                9621.74 |
| TPC-DS Q31    |                1506.27 |                1650.16 |                1589.33 |
| TPC-DS Q32    |                 103.75 |                 106.58 |                 111.92 |
| TPC-DS Q33    |                 336.85 |                 379.81 |                 366.15 |
| TPC-DS Q34    |                  21.36 |                  29.85 |                  24.35 |
| TPC-DS Q35    |                1073.42 |                1440.53 |                1196.36 |
| TPC-DS Q36    |                 311.19 |                 333.93 |                 331.41 |
| TPC-DS Q37    |                 375.13 |                 410.65 |                 403.85 |
| TPC-DS Q38    |                 948.58 |                1042.89 |                1004.49 |
| TPC-DS Q39a+b |                2189.82 |                2647.36 |                2527.91 |
| TPC-DS Q40    |                 104.09 |                 117.94 |                 117.55 |
| TPC-DS Q41    |                 812.51 |                 915.99 |                 862.11 |
| TPC-DS Q42    |                 103.03 |                 197.95 |                 104.03 |
| TPC-DS Q43    |                  22.28 |                  24.70 |                  24.25 |
| TPC-DS Q44    |                 380.31 |                 410.01 |                 414.21 |
| TPC-DS Q45    |                  71.95 |                  84.85 |                  83.82 |
| TPC-DS Q46    |                  28.71 |                  30.43 |                  32.19 |
| TPC-DS Q47    |                1795.35 |                1942.60 |                1854.35 |
| TPC-DS Q48    |                 535.66 |                 595.93 |                 585.06 |
| TPC-DS Q49    |                 487.02 |                 712.97 |                 520.77 |
| TPC-DS Q50    |                 348.95 |                 657.41 |                 429.86 |
| TPC-DS Q51    |                 790.47 |                 815.93 |                 843.18 |
| TPC-DS Q52    |                 100.49 |                 102.78 |                 105.45 |
| TPC-DS Q53    |                 131.59 |                 126.62 |                 135.17 |
| TPC-DS Q54    |                 281.13 |                 352.26 |                 306.29 |
| TPC-DS Q55    |                  97.98 |                  99.21 |                 103.19 |
| TPC-DS Q56    |                 352.49 |                 352.91 |                 378.88 |
| TPC-DS Q57    |                 822.00 |                 835.41 |                 944.75 |
| TPC-DS Q58    |                 328.73 |                 376.47 |                 369.99 |
| TPC-DS Q59    |                 476.62 |                 485.70 |                 534.25 |
| TPC-DS Q60    |                 374.27 |                 367.50 |                 420.81 |
| TPC-DS Q61    |                 119.86 |                 125.78 |                 128.25 |
| TPC-DS Q62    |                 101.96 |                 108.77 |                 129.94 |
| TPC-DS Q63    |                 126.44 |                 128.48 |                 209.19 |
| TPC-DS Q64    |                 735.41 |                 771.05 |                 927.70 |
| TPC-DS Q65    |                 579.29 |                 581.10 |                 805.57 |
| TPC-DS Q66    |                 184.41 |                 183.89 |                 189.45 |
| TPC-DS Q67    |                2838.19 |                2811.10 |                2902.49 |
| TPC-DS Q68    |                  33.75 |                  31.55 |                  32.87 |
| TPC-DS Q69    |                 127.08 |                 121.48 |                 125.42 |
| TPC-DS Q70    |                 401.17 |                 396.79 |                 457.22 |
| TPC-DS Q71    |                 288.32 |                 285.97 |                 307.20 |
| TPC-DS Q72    |                 992.86 |                 958.73 |                1497.40 |
| TPC-DS Q73    |                  26.56 |                  23.63 |                  25.00 |
| TPC-DS Q74    |                 936.52 |                 928.92 |                 941.01 |
| TPC-DS Q75    |                 674.39 |                 663.56 |                 677.14 |
| TPC-DS Q76    |                 219.03 |                 211.02 |                 231.95 |
| TPC-DS Q77    |                 319.64 |                 308.90 |                 390.11 |
| TPC-DS Q78    |                1162.68 |                1275.66 |                1151.08 |
| TPC-DS Q79    |                 118.87 |                 112.60 |                 120.56 |
| TPC-DS Q80    |                 679.38 |                 423.18 |                 449.43 |
| TPC-DS Q81    |               37123.96 |               39631.39 |               38661.58 |
| TPC-DS Q82    |                 393.79 |                 414.82 |                 410.52 |
| TPC-DS Q83    |                  77.50 |                  81.44 |                  78.40 |
| TPC-DS Q84    |                  21.55 |                  22.83 |                  21.33 |
| TPC-DS Q85    |                 299.23 |                 326.62 |                 330.88 |
| TPC-DS Q86    |                 194.61 |                 193.47 |                 220.01 |
| TPC-DS Q87    |                 947.40 |                1213.33 |                1039.11 |
| TPC-DS Q88    |                2281.69 |                2556.68 |                2487.70 |
| TPC-DS Q89    |                 146.87 |                 151.92 |                 153.46 |
| TPC-DS Q90    |                 107.85 |                 108.73 |                 110.48 |
| TPC-DS Q91    |                 129.81 |                 141.15 |                 137.34 |
| TPC-DS Q92    |                  49.63 |                  45.91 |                  48.74 |
| TPC-DS Q93    |                 275.29 |                 226.35 |                 244.80 |
| TPC-DS Q94    |                 137.32 |                 141.14 |                 140.71 |
| TPC-DS Q95    |                3072.39 |                2991.94 |                3366.84 |
| TPC-DS Q96    |                 111.15 |                 109.02 |                 111.07 |
| TPC-DS Q97    |                 380.53 |                 385.02 |                 408.69 |
| TPC-DS Q98    |                 149.82 |                 154.51 |                 256.07 |
| TPC-DS Q99    |                 165.03 |                 170.47 |                 176.17 |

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

All executions use the same database, so loading times are the same.

Per default, all 3 streams use the same random parameters (like YEAR in Q1) and run in ordering Q1-Q99.
You can change this via
* `-xrcp`: Each stream has it's own random parameters
* `-xshq`: Use the ordering per stream as required by the TPC-DS specification

## Reset Scripts

With `-ar`, a reset script runs before each benchmarking round (statistics, persist, counters; e.g. `VACUUM ANALYZE`, `CHECKPOINT` and a statistics reset for PostgreSQL), so every stream starts from a comparable state.
See [Reset scripts](DBMS.md#reset-scripts--ar) for what each DBMS does.

## Use Persistent Storage

The default behaviour of bexhoma is that the database is stored inside the ephemeral storage of the Docker container.
If your cluster allows dynamic provisioning of volumes, you might request a persistent storage of a certain type (storageClass) and size.
With repetitions (`-nc`), `-rsr` removes an existing volume only before the first repetition and later repetitions reuse it without loading; `-rsrp` removes it before every repetition. See [Concepts](Concepts.md).

Example:
```bash
bexhoma tpcds \
  -dbms PostgreSQL \
  -sf 1 \
  -nc 2 \
  -nlp 8 \
  -nlt 8 \
  -xii -xic -xis \
  -xdt \
  -ms $BEXHOMA_MS \
  -t 1200 \
  -lr 64Gi \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  --set deployment[bexhoma-deployment-postgres].container[dbms].random_page_cost=1.1 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].effective_io_concurrency=200 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].io_method=io_uring \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_parallel_workers_per_gather=2 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_parallel_workers=4 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_worker_processes=6 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].shared_buffers=20GB \
  --set deployment[bexhoma-deployment-postgres].container[dbms].effective_cache_size=48GB \
  --set deployment[bexhoma-deployment-postgres].container[dbms].work_mem=1GB \
  --set deployment[bexhoma-deployment-postgres].container[dbms].maintenance_work_mem=2GB \
  run &>$LOG_DIR/docs_tpcds_postgresql_storage.log
```
The following status shows a volume of type `shared`.
Every experiment running TPC-DS of SF=1 at MonetDB will take the database from this volume and skip loading.
In this example `-nc` is set to two, that is the complete experiment is repeated twice for statistical confidence.
The first instance of MonetDB mounts the volume and generates the data.
All other instances just use the database without generating and loading data.

```bash
+-----------------------------------------+-----------------+--------------+--------------+-------------------+------------+----------------------+-----------+----------+--------+--------+
| Volumes                                 | configuration   | experiment   | loaded [s]   |   timeLoading [s] | dbms       | storage_class_name   | storage   | status   | size   | used   |
+=========================================+=================+==============+==============+===================+============+======================+===========+==========+========+========+
| bexhoma-storage-monetdb-tpcds-1         | monetdb         | tpcds-1      | True         |               151 | MonetDB    | shared               | 30Gi      | Bound    | 10G    | 2.0G   |
+-----------------------------------------+-----------------+--------------+--------------+-------------------+------------+----------------------+-----------+----------+--------+--------+
| bexhoma-storage-monetdb-tpcds-3         | monetdb         | tpcds-3      | True         |               393 | MonetDB    | shared               | 100Gi     | Bound    | 100G   | 5.4G   |
+-----------------------------------------+-----------------+--------------+--------------+-------------------+------------+----------------------+-----------+----------+--------+--------+
| bexhoma-storage-monetdb-tpcds-100       | monetdb         | tpcds-100    | True         |              4019 | MonetDB    | shared               | 300Gi     | Bound    | 300G   | 156G   |
+-----------------------------------------+-----------------+--------------+--------------+-------------------+------------+----------------------+-----------+----------+--------+--------+

+---------------+--------------+--------------+---------------+
| 1707740320    | sut          |   loaded [s] | benchmarker   |
+===============+==============+==============+===============+
| MonetDB-BHT-8 | (1. Running) |       185.41 | (1. Running)  |
+---------------+--------------+--------------+---------------+
```

The result looks something like

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpcds_postgresql_storage_summary.md" target="_blank" rel="noopener">docs_tpcds_postgresql_storage.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-DS Queries SF=1
* Type: tpcds
* Duration: 1090s 
* Code: 1796917745
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1200.
  * Data transfer volume per query is also measured.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.6.
  * Experiment is limited to DBMS ['PostgreSQL'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [8] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run 2 times.
  * Maximum DBMS across the whole cluster is 10.
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * Deployment parameter overrides: [({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'random_page_cost', 'target': 'container'}, '1.1'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'effective_io_concurrency', 'target': 'container'}, '200'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'io_method', 'target': 'container'}, 'io_uring'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_parallel_workers_per_gather', 'target': 'container'}, '2'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_parallel_workers', 'target': 'container'}, '4'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_worker_processes', 'target': 'container'}, '6'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'shared_buffers', 'target': 'container'}, '20GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'effective_cache_size', 'target': 'container'}, '48GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'work_mem', 'target': 'container'}, '1GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'maintenance_work_mem', 'target': 'container'}, '2GB')].
  * SUT requests 4 CPU and 64Gi RAM. RAM limit is 64Gi.

### Connections
* postgresql-1-1-1-1-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1132846
  * datadisk:5791
  * volume_size:49G
  * volume_used:5.7G
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=6', '-c', 'max_parallel_workers=4', '-c', 'max_parallel_workers_per_gather=2', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=20GB', '-c', 'effective_cache_size=48GB', '-c', 'work_mem=1GB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'random_page_cost=1.1', '-c', 'effective_io_concurrency=200', '-c', 'io_method=io_uring']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796917745
* postgresql-1-2-1-1-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1170261
  * datadisk:5791
  * volume_size:49G
  * volume_used:5.7G
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=6', '-c', 'max_parallel_workers=4', '-c', 'max_parallel_workers_per_gather=2', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=20GB', '-c', 'effective_cache_size=48GB', '-c', 'work_mem=1GB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'random_page_cost=1.1', '-c', 'effective_io_concurrency=200', '-c', 'io_method=io_uring']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796917745

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: PostgreSQL-1-2

### Data Parameters of Reused Volumes
* PostgreSQL-1: DDL values of the volume: index_method=btree
* PostgreSQL-1: loading values of the volume: script=Schema, indexing=Index_and_Constraints_and_Statistics

### Ingestion
* PostgreSQL-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1796917745-64f785dc45-2xvtc: 0
* bexhoma-sut-postgresql-1-1796917745-7ff698bdb-vkzj5: 0

### Workflow

#### Actual

* DBMS PostgreSQL-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS PostgreSQL-1 - Experiment 2 Client 1: tpcds (1 pods)

#### Planned

* DBMS PostgreSQL-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS PostgreSQL-1 - Experiment 2 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| PostgreSQL-1-1 |                1 |    1 |       92.00 |           3.00 |            0.00 |         37.00 |           43.00 |              8 |         0 |             | None           |             0 | False         |               39.13 | False               |
| PostgreSQL-1-2 |                2 |    1 |       92.00 |           3.00 |            0.00 |         37.00 |           43.00 |              8 |         0 |             | None           |             0 | False         |               39.13 | True                |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        191 |            0.40 |             9299.92 |           1865.97 |          -1 |
| postgresql-1-2-1-1-1 | postgresql-1-2-1 | postgresql-1-2-1-1 |                2 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        188 |            0.41 |             9026.42 |           1895.74 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        191 |            0.40 |             9299.92 |           1865.97 |          -1 |
| postgresql-1-2-1 | postgresql-1-2-1 |                2 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        188 |            0.41 |             9026.42 |           1895.74 |          -1 |

#### Query Completion per Phase

| phase            |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:-----------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| postgresql-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |
| postgresql-1-2-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   postgresql-1-1-1-1-1 |   postgresql-1-2-1-1-1 |
|:--------------|-----------------------:|-----------------------:|
| TPC-DS Q1     |                 140.15 |                 224.65 |
| TPC-DS Q2     |                 510.80 |                 511.39 |
| TPC-DS Q3     |                 115.69 |                 244.68 |
| TPC-DS Q4     |                6189.93 |                7636.07 |
| TPC-DS Q5     |                 526.84 |                 592.57 |
| TPC-DS Q6     |               62676.81 |               60805.66 |
| TPC-DS Q7     |                 435.71 |                 398.00 |
| TPC-DS Q8     |                  57.77 |                  59.71 |
| TPC-DS Q9     |                2360.79 |                2320.21 |
| TPC-DS Q10    |                1103.80 |                2915.41 |
| TPC-DS Q11    |                4103.58 |                3987.17 |
| TPC-DS Q12    |                  65.11 |                  60.39 |
| TPC-DS Q13    |                 674.25 |                 552.06 |
| TPC-DS Q14a+b |                2711.75 |                2716.02 |
| TPC-DS Q15    |                 121.39 |                 117.55 |
| TPC-DS Q16    |                 239.85 |                 223.04 |
| TPC-DS Q17    |                 310.33 |                 341.87 |
| TPC-DS Q18    |                 452.92 |                 428.43 |
| TPC-DS Q19    |                 159.90 |                 141.66 |
| TPC-DS Q20    |                  94.42 |                  93.51 |
| TPC-DS Q21    |                 277.11 |                 389.98 |
| TPC-DS Q22    |                4065.26 |                3210.89 |
| TPC-DS Q23a+b |                3947.01 |                3997.66 |
| TPC-DS Q24a+b |                 129.92 |                 103.45 |
| TPC-DS Q25    |                 318.91 |                 288.63 |
| TPC-DS Q26    |                 279.14 |                 220.45 |
| TPC-DS Q27    |                 399.93 |                 417.39 |
| TPC-DS Q28    |                1777.71 |                1659.19 |
| TPC-DS Q29    |                 343.02 |                 306.68 |
| TPC-DS Q30    |                9188.57 |                9284.84 |
| TPC-DS Q31    |                1607.91 |                1633.26 |
| TPC-DS Q32    |                 113.32 |                 133.18 |
| TPC-DS Q33    |                 375.57 |                 367.95 |
| TPC-DS Q34    |                  37.22 |                  24.99 |
| TPC-DS Q35    |                1129.91 |                1134.31 |
| TPC-DS Q36    |                 347.10 |                 316.14 |
| TPC-DS Q37    |                 402.76 |                 411.17 |
| TPC-DS Q38    |                1021.62 |                 985.61 |
| TPC-DS Q39a+b |                2548.02 |                2429.34 |
| TPC-DS Q40    |                 133.12 |                 113.62 |
| TPC-DS Q41    |                1084.57 |                 980.51 |
| TPC-DS Q42    |                 107.69 |                  97.11 |
| TPC-DS Q43    |                 247.88 |                 221.28 |
| TPC-DS Q44    |                 453.44 |                 462.07 |
| TPC-DS Q45    |                  84.68 |                  78.73 |
| TPC-DS Q46    |                  34.88 |                  28.09 |
| TPC-DS Q47    |                1620.53 |                1591.74 |
| TPC-DS Q48    |                 615.80 |                 577.22 |
| TPC-DS Q49    |                 517.62 |                 554.21 |
| TPC-DS Q50    |                 415.05 |                 450.96 |
| TPC-DS Q51    |                 881.00 |                 876.54 |
| TPC-DS Q52    |                 103.29 |                 102.74 |
| TPC-DS Q53    |                 140.54 |                 129.86 |
| TPC-DS Q54    |                  75.63 |                  78.95 |
| TPC-DS Q55    |                 100.72 |                  97.67 |
| TPC-DS Q56    |                 322.46 |                 344.60 |
| TPC-DS Q57    |                 916.96 |                 939.39 |
| TPC-DS Q58    |                 364.64 |                 402.34 |
| TPC-DS Q59    |                 516.60 |                 541.17 |
| TPC-DS Q60    |                 415.59 |                 395.49 |
| TPC-DS Q61    |                 119.36 |                 128.85 |
| TPC-DS Q62    |                  92.81 |                  91.25 |
| TPC-DS Q63    |                 132.72 |                 127.23 |
| TPC-DS Q64    |                 675.01 |                 702.70 |
| TPC-DS Q65    |                 630.53 |                 574.14 |
| TPC-DS Q66    |                 183.27 |                 452.70 |
| TPC-DS Q67    |                3015.61 |                3457.21 |
| TPC-DS Q68    |                  36.52 |                  33.53 |
| TPC-DS Q69    |                 328.56 |                 336.73 |
| TPC-DS Q70    |                 414.88 |                 420.39 |
| TPC-DS Q71    |                 444.78 |                 283.17 |
| TPC-DS Q72    |                 870.20 |                1025.03 |
| TPC-DS Q73    |                  22.94 |                  24.85 |
| TPC-DS Q74    |                 918.68 |                 995.75 |
| TPC-DS Q75    |                 666.44 |                 684.23 |
| TPC-DS Q76    |                 141.82 |                 172.57 |
| TPC-DS Q77    |                 316.23 |                 402.66 |
| TPC-DS Q78    |                1665.05 |                1768.20 |
| TPC-DS Q79    |                 235.54 |                 178.99 |
| TPC-DS Q80    |                 739.04 |                 397.71 |
| TPC-DS Q81    |               38021.58 |               37381.47 |
| TPC-DS Q82    |                 399.13 |                 678.12 |
| TPC-DS Q83    |                  74.83 |                 136.50 |
| TPC-DS Q84    |                  22.47 |                  21.43 |
| TPC-DS Q85    |                 325.50 |                 299.86 |
| TPC-DS Q86    |                 194.92 |                 170.65 |
| TPC-DS Q87    |                 919.10 |                 935.60 |
| TPC-DS Q88    |                2697.37 |                2322.29 |
| TPC-DS Q89    |                 145.21 |                 135.05 |
| TPC-DS Q90    |                  97.32 |                 147.92 |
| TPC-DS Q91    |                 118.02 |                 292.23 |
| TPC-DS Q92    |                  62.28 |                 123.60 |
| TPC-DS Q93    |                 280.89 |                 281.05 |
| TPC-DS Q94    |                 166.93 |                 171.54 |
| TPC-DS Q95    |                3009.25 |                2929.59 |
| TPC-DS Q96    |                 112.27 |                 108.21 |
| TPC-DS Q97    |                 653.60 |                 385.57 |
| TPC-DS Q98    |                 154.05 |                 158.74 |
| TPC-DS Q99    |                 191.66 |                 189.46 |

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


The loading times for both instances of loading are the same, since both relate to the same process of ingesting into the database.
Note the added section about `volume_size` and `volume_used` in the connections section.









## Profiling Benchmark

Bexhoma includes a data profiling benchmark as in [1].
> We differentiate between metric attributes (INTEGER, DOUBLE, DECIMAL) and nominal attributes (others). We seek to obtain basic statistics about the attributes and we use COUNT, COUNT NULL (missing values), COUNT DISTINCT and the distribution: MIN, MAX, truncated AVG of values (metric) or of frequencies (nominal). We query for these 6 statistics per attribute and this yields 429 profiling queries. 

In [1] the benchmark is used to assess node stability and to compare performance of DBMS and cloud providers.

[1] [Orchestrating DBMS Benchmarking in the Cloud with Kubernetes](https://doi.org/10.1007/978-3-030-94437-7_6)
> Erdelt P.K. (2022)
> Orchestrating DBMS Benchmarking in the Cloud with Kubernetes.
> In: Nambiar R., Poess M. (eds) Performance Evaluation and Benchmarking. TPCTC 2021.
> Lecture Notes in Computer Science, vol 13169. Springer, Cham.
> https://doi.org/10.1007/978-3-030-94437-7_6

This runs it at TPC-DS SF=10 in PostgreSQL:


```bash
bexhoma tpcds \
  -dbms PostgreSQL \
  -sf 10 \
  -ne 1,1 \
  -nlp 8 \
  -nlt 8 \
  -xii -xic -xis \
  -xdt \
  -m \
  -ms $BEXHOMA_MS \
  -lr 64Gi \
  -rr 64Gi \
  -rss 100Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  --set deployment[bexhoma-deployment-postgres].container[dbms].random_page_cost=1.1 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].effective_io_concurrency=200 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].io_method=io_uring \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_parallel_workers_per_gather=2 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_parallel_workers=4 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_worker_processes=6 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].shared_buffers=20GB \
  --set deployment[bexhoma-deployment-postgres].container[dbms].effective_cache_size=48GB \
  --set deployment[bexhoma-deployment-postgres].container[dbms].work_mem=1GB \
  --set deployment[bexhoma-deployment-postgres].container[dbms].maintenance_work_mem=2GB \
  profiling &>$LOG_DIR/docs_tpcds_postgresql_profiling.log
```

### Evaluate Results

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpcds_postgresql_profiling_summary.md" target="_blank" rel="noopener">docs_tpcds_postgresql_profiling.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-DS Data Profiling SF=10
* Type: tpcds
* Duration: 1969s 
* Code: 1796918913
* We compute for all columns: Minimum, maximum, average, count, count distinct, count NULL and non NULL entries and coefficient of variation.
* This experiment compares imported TPC-DS data sets in different DBMS.
  * TPC-DS (SF=10) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.6.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Experiment is limited to DBMS ['PostgreSQL'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database is persisted to disk of type nvme and size 100Gi.
  * Loading is tested with [8] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1, 1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Deployment parameter overrides: [({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'random_page_cost', 'target': 'container'}, '1.1'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'effective_io_concurrency', 'target': 'container'}, '200'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'io_method', 'target': 'container'}, 'io_uring'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_parallel_workers_per_gather', 'target': 'container'}, '2'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_parallel_workers', 'target': 'container'}, '4'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_worker_processes', 'target': 'container'}, '6'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'shared_buffers', 'target': 'container'}, '20GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'effective_cache_size', 'target': 'container'}, '48GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'work_mem', 'target': 'container'}, '1GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'maintenance_work_mem', 'target': 'container'}, '2GB')].
  * SUT requests 4 CPU and 64Gi RAM. RAM limit is 64Gi.

### Connections
* postgresql-1-1-1-1-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1160839
  * datadisk:60749
  * volume_size:98G
  * volume_used:60G
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=6', '-c', 'max_parallel_workers=4', '-c', 'max_parallel_workers_per_gather=2', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=20GB', '-c', 'effective_cache_size=48GB', '-c', 'work_mem=1GB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'random_page_cost=1.1', '-c', 'effective_io_concurrency=200', '-c', 'io_method=io_uring']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * eval_parameters
    * code:1796918913
* postgresql-1-1-2-1-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1155095
  * datadisk:60749
  * volume_size:98G
  * volume_used:60G
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=6', '-c', 'max_parallel_workers=4', '-c', 'max_parallel_workers_per_gather=2', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=20GB', '-c', 'effective_cache_size=48GB', '-c', 'work_mem=1GB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'random_page_cost=1.1', '-c', 'effective_io_concurrency=200', '-c', 'io_method=io_uring']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * eval_parameters
    * code:1796918913

### Reused Storage
* loading skipped, loading times inherited from an earlier experiment: PostgreSQL-1

### Data Parameters of Reused Volumes
* PostgreSQL-1: loading values of the volume: script=Schema, indexing=Index_and_Constraints_and_Statistics
* no label on the volume (loaded before the labels existed), assumed as requested: PostgreSQL-1 index_method

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1796918913-7f6dc857b9-9wzcb: 0

### Workflow

#### Actual

* DBMS PostgreSQL-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS PostgreSQL-1 - Experiment 1 Client 2: tpcds (1 pods)

#### Planned

* DBMS PostgreSQL-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS PostgreSQL-1 - Experiment 1 Client 2: tpcds (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| PostgreSQL-1-1 |                1 |   10 |      757.00 |           2.00 |            1.00 |        447.00 |          296.00 |              0 |         0 |             | None           |             0 | False         |               47.56 | True                |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |              429 |                 429 |       1056 |            0.06 |           633736.09 |          14625.00 |          -1 |
| postgresql-1-1-2-1-1 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       1 | 10.00 |              429 |                 429 |        630 |            0.05 |           746616.14 |          24514.29 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |              429 |                 429 |       1056 |            0.06 |           633736.09 |          14625.00 |          -1 |
| postgresql-1-1-2 | postgresql-1-1-2 |                1 |        2 |               1 |           1 | 10.00 |              429 |                 429 |        630 |            0.05 |           746616.14 |          24514.29 |          -1 |

#### Query Completion per Phase

| phase            |   pods | statistics_tab about call_center.cc_call_center_sk - all   | statistics_tab about call_center.cc_call_center_id - all   | statistics_tab about call_center.cc_rec_start_date - all   | statistics_tab about call_center.cc_rec_end_date - all   | statistics_tab about call_center.cc_closed_date_sk - all   | statistics_tab about call_center.cc_open_date_sk - all   | statistics_tab about call_center.cc_name - all   | statistics_tab about call_center.cc_class - all   | statistics_tab about call_center.cc_employees - all   | statistics_tab about call_center.cc_sq_ft - all   | statistics_tab about call_center.cc_hours - all   | statistics_tab about call_center.cc_manager - all   | statistics_tab about call_center.cc_mkt_id - all   | statistics_tab about call_center.cc_mkt_class - all   | statistics_tab about call_center.cc_mkt_desc - all   | statistics_tab about call_center.cc_market_manager - all   | statistics_tab about call_center.cc_division - all   | statistics_tab about call_center.cc_division_name - all   | statistics_tab about call_center.cc_company - all   | statistics_tab about call_center.cc_company_name - all   | statistics_tab about call_center.cc_street_number - all   | statistics_tab about call_center.cc_street_name - all   | statistics_tab about call_center.cc_street_type - all   | statistics_tab about call_center.cc_suite_number - all   | statistics_tab about call_center.cc_city - all   | statistics_tab about call_center.cc_county - all   | statistics_tab about call_center.cc_state - all   | statistics_tab about call_center.cc_zip - all   | statistics_tab about call_center.cc_country - all   | statistics_tab about call_center.cc_gmt_offset - all   | statistics_tab about call_center.cc_tax_percentage - all   | statistics_tab about catalog_page.cp_catalog_page_sk - all   | statistics_tab about catalog_page.cp_catalog_page_id - all   | statistics_tab about catalog_page.cp_start_date_sk - all   | statistics_tab about catalog_page.cp_end_date_sk - all   | statistics_tab about catalog_page.cp_department - all   | statistics_tab about catalog_page.cp_catalog_number - all   | statistics_tab about catalog_page.cp_catalog_page_number - all   | statistics_tab about catalog_page.cp_description - all   | statistics_tab about catalog_page.cp_type - all   | statistics_tab about catalog_returns.cr_returned_date_sk - all   | statistics_tab about catalog_returns.cr_returned_time_sk - all   | statistics_tab about catalog_returns.cr_item_sk - all   | statistics_tab about catalog_returns.cr_refunded_customer_sk - all   | statistics_tab about catalog_returns.cr_refunded_cdemo_sk - all   | statistics_tab about catalog_returns.cr_refunded_hdemo_sk - all   | statistics_tab about catalog_returns.cr_refunded_addr_sk - all   | statistics_tab about catalog_returns.cr_returning_customer_sk - all   | statistics_tab about catalog_returns.cr_returning_cdemo_sk - all   | statistics_tab about catalog_returns.cr_returning_hdemo_sk - all   | statistics_tab about catalog_returns.cr_returning_addr_sk - all   | statistics_tab about catalog_returns.cr_call_center_sk - all   | statistics_tab about catalog_returns.cr_catalog_page_sk - all   | statistics_tab about catalog_returns.cr_ship_mode_sk - all   | statistics_tab about catalog_returns.cr_warehouse_sk - all   | statistics_tab about catalog_returns.cr_reason_sk - all   | statistics_tab about catalog_returns.cr_order_number - all   | statistics_tab about catalog_returns.cr_return_quantity - all   | statistics_tab about catalog_returns.cr_return_amount - all   | statistics_tab about catalog_returns.cr_return_tax - all   | statistics_tab about catalog_returns.cr_return_amt_inc_tax - all   | statistics_tab about catalog_returns.cr_fee - all   | statistics_tab about catalog_returns.cr_return_ship_cost - all   | statistics_tab about catalog_returns.cr_refunded_cash - all   | statistics_tab about catalog_returns.cr_reversed_charge - all   | statistics_tab about catalog_returns.cr_store_credit - all   | statistics_tab about catalog_returns.cr_net_loss - all   | statistics_tab about catalog_sales.cs_sold_date_sk - all   | statistics_tab about catalog_sales.cs_sold_time_sk - all   | statistics_tab about catalog_sales.cs_ship_date_sk - all   | statistics_tab about catalog_sales.cs_bill_customer_sk - all   | statistics_tab about catalog_sales.cs_bill_cdemo_sk - all   | statistics_tab about catalog_sales.cs_bill_hdemo_sk - all   | statistics_tab about catalog_sales.cs_bill_addr_sk - all   | statistics_tab about catalog_sales.cs_ship_customer_sk - all   | statistics_tab about catalog_sales.cs_ship_cdemo_sk - all   | statistics_tab about catalog_sales.cs_ship_hdemo_sk - all   | statistics_tab about catalog_sales.cs_ship_addr_sk - all   | statistics_tab about catalog_sales.cs_call_center_sk - all   | statistics_tab about catalog_sales.cs_catalog_page_sk - all   | statistics_tab about catalog_sales.cs_ship_mode_sk - all   | statistics_tab about catalog_sales.cs_warehouse_sk - all   | statistics_tab about catalog_sales.cs_item_sk - all   | statistics_tab about catalog_sales.cs_promo_sk - all   | statistics_tab about catalog_sales.cs_order_number - all   | statistics_tab about catalog_sales.cs_quantity - all   | statistics_tab about catalog_sales.cs_wholesale_cost - all   | statistics_tab about catalog_sales.cs_list_price - all   | statistics_tab about catalog_sales.cs_sales_price - all   | statistics_tab about catalog_sales.cs_ext_discount_amt - all   | statistics_tab about catalog_sales.cs_ext_sales_price - all   | statistics_tab about catalog_sales.cs_ext_wholesale_cost - all   | statistics_tab about catalog_sales.cs_ext_list_price - all   | statistics_tab about catalog_sales.cs_ext_tax - all   | statistics_tab about catalog_sales.cs_coupon_amt - all   | statistics_tab about catalog_sales.cs_ext_ship_cost - all   | statistics_tab about catalog_sales.cs_net_paid - all   | statistics_tab about catalog_sales.cs_net_paid_inc_tax - all   | statistics_tab about catalog_sales.cs_net_paid_inc_ship - all   | statistics_tab about catalog_sales.cs_net_paid_inc_ship_tax - all   | statistics_tab about catalog_sales.cs_net_profit - all   | statistics_tab about customer.c_customer_sk - all   | statistics_tab about customer.c_customer_id - all   | statistics_tab about customer.c_current_cdemo_sk - all   | statistics_tab about customer.c_current_hdemo_sk - all   | statistics_tab about customer.c_current_addr_sk - all   | statistics_tab about customer.c_first_shipto_date_sk - all   | statistics_tab about customer.c_first_sales_date_sk - all   | statistics_tab about customer.c_salutation - all   | statistics_tab about customer.c_first_name - all   | statistics_tab about customer.c_last_name - all   | statistics_tab about customer.c_preferred_cust_flag - all   | statistics_tab about customer.c_birth_day - all   | statistics_tab about customer.c_birth_month - all   | statistics_tab about customer.c_birth_year - all   | statistics_tab about customer.c_birth_country - all   | statistics_tab about customer.c_login - all   | statistics_tab about customer.c_email_address - all   | statistics_tab about customer.c_last_review_date - all   | statistics_tab about customer_address.ca_address_sk - all   | statistics_tab about customer_address.ca_address_id - all   | statistics_tab about customer_address.ca_street_number - all   | statistics_tab about customer_address.ca_street_name - all   | statistics_tab about customer_address.ca_street_type - all   | statistics_tab about customer_address.ca_suite_number - all   | statistics_tab about customer_address.ca_city - all   | statistics_tab about customer_address.ca_county - all   | statistics_tab about customer_address.ca_state - all   | statistics_tab about customer_address.ca_zip - all   | statistics_tab about customer_address.ca_country - all   | statistics_tab about customer_address.ca_gmt_offset - all   | statistics_tab about customer_address.ca_location_type - all   | statistics_tab about customer_demographics.cd_demo_sk - all   | statistics_tab about customer_demographics.cd_gender - all   | statistics_tab about customer_demographics.cd_marital_status - all   | statistics_tab about customer_demographics.cd_education_status - all   | statistics_tab about customer_demographics.cd_purchase_estimate - all   | statistics_tab about customer_demographics.cd_credit_rating - all   | statistics_tab about customer_demographics.cd_dep_count - all   | statistics_tab about customer_demographics.cd_dep_employed_count - all   | statistics_tab about customer_demographics.cd_dep_college_count - all   | statistics_tab about date_dim.d_date_sk - all   | statistics_tab about date_dim.d_date_id - all   | statistics_tab about date_dim.d_date - all   | statistics_tab about date_dim.d_month_seq - all   | statistics_tab about date_dim.d_week_seq - all   | statistics_tab about date_dim.d_quarter_seq - all   | statistics_tab about date_dim.d_year - all   | statistics_tab about date_dim.d_dow - all   | statistics_tab about date_dim.d_moy - all   | statistics_tab about date_dim.d_dom - all   | statistics_tab about date_dim.d_qoy - all   | statistics_tab about date_dim.d_fy_year - all   | statistics_tab about date_dim.d_fy_quarter_seq - all   | statistics_tab about date_dim.d_fy_week_seq - all   | statistics_tab about date_dim.d_day_name - all   | statistics_tab about date_dim.d_quarter_name - all   | statistics_tab about date_dim.d_holiday - all   | statistics_tab about date_dim.d_weekend - all   | statistics_tab about date_dim.d_following_holiday - all   | statistics_tab about date_dim.d_first_dom - all   | statistics_tab about date_dim.d_last_dom - all   | statistics_tab about date_dim.d_same_day_ly - all   | statistics_tab about date_dim.d_same_day_lq - all   | statistics_tab about date_dim.d_current_day - all   | statistics_tab about date_dim.d_current_week - all   | statistics_tab about date_dim.d_current_month - all   | statistics_tab about date_dim.d_current_quarter - all   | statistics_tab about date_dim.d_current_year - all   | statistics_tab about dbgen_version.dv_version - all   | statistics_tab about dbgen_version.dv_create_date - all   | statistics_tab about dbgen_version.dv_create_time - all   | statistics_tab about dbgen_version.dv_cmdline_args - all   | statistics_tab about household_demographics.hd_demo_sk - all   | statistics_tab about household_demographics.hd_income_band_sk - all   | statistics_tab about household_demographics.hd_buy_potential - all   | statistics_tab about household_demographics.hd_dep_count - all   | statistics_tab about household_demographics.hd_vehicle_count - all   | statistics_tab about income_band.ib_income_band_sk - all   | statistics_tab about income_band.ib_lower_bound - all   | statistics_tab about income_band.ib_upper_bound - all   | statistics_tab about inventory.inv_date_sk - all   | statistics_tab about inventory.inv_item_sk - all   | statistics_tab about inventory.inv_warehouse_sk - all   | statistics_tab about inventory.inv_quantity_on_hand - all   | statistics_tab about item.i_item_sk - all   | statistics_tab about item.i_item_id - all   | statistics_tab about item.i_rec_start_date - all   | statistics_tab about item.i_rec_end_date - all   | statistics_tab about item.i_item_desc - all   | statistics_tab about item.i_current_price - all   | statistics_tab about item.i_wholesale_cost - all   | statistics_tab about item.i_brand_id - all   | statistics_tab about item.i_brand - all   | statistics_tab about item.i_class_id - all   | statistics_tab about item.i_class - all   | statistics_tab about item.i_category_id - all   | statistics_tab about item.i_category - all   | statistics_tab about item.i_manufact_id - all   | statistics_tab about item.i_manufact - all   | statistics_tab about item.i_size - all   | statistics_tab about item.i_formulation - all   | statistics_tab about item.i_color - all   | statistics_tab about item.i_units - all   | statistics_tab about item.i_container - all   | statistics_tab about item.i_manager_id - all   | statistics_tab about item.i_product_name - all   | statistics_tab about promotion.p_promo_sk - all   | statistics_tab about promotion.p_promo_id - all   | statistics_tab about promotion.p_start_date_sk - all   | statistics_tab about promotion.p_end_date_sk - all   | statistics_tab about promotion.p_item_sk - all   | statistics_tab about promotion.p_cost - all   | statistics_tab about promotion.p_response_target - all   | statistics_tab about promotion.p_promo_name - all   | statistics_tab about promotion.p_channel_dmail - all   | statistics_tab about promotion.p_channel_email - all   | statistics_tab about promotion.p_channel_catalog - all   | statistics_tab about promotion.p_channel_tv - all   | statistics_tab about promotion.p_channel_radio - all   | statistics_tab about promotion.p_channel_press - all   | statistics_tab about promotion.p_channel_event - all   | statistics_tab about promotion.p_channel_demo - all   | statistics_tab about promotion.p_channel_details - all   | statistics_tab about promotion.p_purpose - all   | statistics_tab about promotion.p_discount_active - all   | statistics_tab about reason.r_reason_sk - all   | statistics_tab about reason.r_reason_id - all   | statistics_tab about reason.r_reason_desc - all   | statistics_tab about ship_mode.sm_ship_mode_sk - all   | statistics_tab about ship_mode.sm_ship_mode_id - all   | statistics_tab about ship_mode.sm_type - all   | statistics_tab about ship_mode.sm_code - all   | statistics_tab about ship_mode.sm_carrier - all   | statistics_tab about ship_mode.sm_contract - all   | statistics_tab about store.s_store_sk - all   | statistics_tab about store.s_store_id - all   | statistics_tab about store.s_rec_start_date - all   | statistics_tab about store.s_rec_end_date - all   | statistics_tab about store.s_closed_date_sk - all   | statistics_tab about store.s_store_name - all   | statistics_tab about store.s_number_employees - all   | statistics_tab about store.s_floor_space - all   | statistics_tab about store.s_hours - all   | statistics_tab about store.s_manager - all   | statistics_tab about store.s_market_id - all   | statistics_tab about store.s_geography_class - all   | statistics_tab about store.s_market_desc - all   | statistics_tab about store.s_market_manager - all   | statistics_tab about store.s_division_id - all   | statistics_tab about store.s_division_name - all   | statistics_tab about store.s_company_id - all   | statistics_tab about store.s_company_name - all   | statistics_tab about store.s_street_number - all   | statistics_tab about store.s_street_name - all   | statistics_tab about store.s_street_type - all   | statistics_tab about store.s_suite_number - all   | statistics_tab about store.s_city - all   | statistics_tab about store.s_county - all   | statistics_tab about store.s_state - all   | statistics_tab about store.s_zip - all   | statistics_tab about store.s_country - all   | statistics_tab about store.s_gmt_offset - all   | statistics_tab about store.s_tax_precentage - all   | statistics_tab about store_returns.sr_returned_date_sk - all   | statistics_tab about store_returns.sr_return_time_sk - all   | statistics_tab about store_returns.sr_item_sk - all   | statistics_tab about store_returns.sr_customer_sk - all   | statistics_tab about store_returns.sr_cdemo_sk - all   | statistics_tab about store_returns.sr_hdemo_sk - all   | statistics_tab about store_returns.sr_addr_sk - all   | statistics_tab about store_returns.sr_store_sk - all   | statistics_tab about store_returns.sr_reason_sk - all   | statistics_tab about store_returns.sr_ticket_number - all   | statistics_tab about store_returns.sr_return_quantity - all   | statistics_tab about store_returns.sr_return_amt - all   | statistics_tab about store_returns.sr_return_tax - all   | statistics_tab about store_returns.sr_return_amt_inc_tax - all   | statistics_tab about store_returns.sr_fee - all   | statistics_tab about store_returns.sr_return_ship_cost - all   | statistics_tab about store_returns.sr_refunded_cash - all   | statistics_tab about store_returns.sr_reversed_charge - all   | statistics_tab about store_returns.sr_store_credit - all   | statistics_tab about store_returns.sr_net_loss - all   | statistics_tab about store_sales.ss_sold_date_sk - all   | statistics_tab about store_sales.ss_sold_time_sk - all   | statistics_tab about store_sales.ss_item_sk - all   | statistics_tab about store_sales.ss_customer_sk - all   | statistics_tab about store_sales.ss_cdemo_sk - all   | statistics_tab about store_sales.ss_hdemo_sk - all   | statistics_tab about store_sales.ss_addr_sk - all   | statistics_tab about store_sales.ss_store_sk - all   | statistics_tab about store_sales.ss_promo_sk - all   | statistics_tab about store_sales.ss_ticket_number - all   | statistics_tab about store_sales.ss_quantity - all   | statistics_tab about store_sales.ss_wholesale_cost - all   | statistics_tab about store_sales.ss_list_price - all   | statistics_tab about store_sales.ss_sales_price - all   | statistics_tab about store_sales.ss_ext_discount_amt - all   | statistics_tab about store_sales.ss_ext_sales_price - all   | statistics_tab about store_sales.ss_ext_wholesale_cost - all   | statistics_tab about store_sales.ss_ext_list_price - all   | statistics_tab about store_sales.ss_ext_tax - all   | statistics_tab about store_sales.ss_coupon_amt - all   | statistics_tab about store_sales.ss_net_paid - all   | statistics_tab about store_sales.ss_net_paid_inc_tax - all   | statistics_tab about store_sales.ss_net_profit - all   | statistics_tab about time_dim.t_time_sk - all   | statistics_tab about time_dim.t_time_id - all   | statistics_tab about time_dim.t_time - all   | statistics_tab about time_dim.t_hour - all   | statistics_tab about time_dim.t_minute - all   | statistics_tab about time_dim.t_second - all   | statistics_tab about time_dim.t_am_pm - all   | statistics_tab about time_dim.t_shift - all   | statistics_tab about time_dim.t_sub_shift - all   | statistics_tab about time_dim.t_meal_time - all   | statistics_tab about warehouse.w_warehouse_sk - all   | statistics_tab about warehouse.w_warehouse_id - all   | statistics_tab about warehouse.w_warehouse_name - all   | statistics_tab about warehouse.w_warehouse_sq_ft - all   | statistics_tab about warehouse.w_street_number - all   | statistics_tab about warehouse.w_street_name - all   | statistics_tab about warehouse.w_street_type - all   | statistics_tab about warehouse.w_suite_number - all   | statistics_tab about warehouse.w_city - all   | statistics_tab about warehouse.w_county - all   | statistics_tab about warehouse.w_state - all   | statistics_tab about warehouse.w_zip - all   | statistics_tab about warehouse.w_country - all   | statistics_tab about warehouse.w_gmt_offset - all   | statistics_tab about web_page.wp_web_page_sk - all   | statistics_tab about web_page.wp_web_page_id - all   | statistics_tab about web_page.wp_rec_start_date - all   | statistics_tab about web_page.wp_rec_end_date - all   | statistics_tab about web_page.wp_creation_date_sk - all   | statistics_tab about web_page.wp_access_date_sk - all   | statistics_tab about web_page.wp_autogen_flag - all   | statistics_tab about web_page.wp_customer_sk - all   | statistics_tab about web_page.wp_url - all   | statistics_tab about web_page.wp_type - all   | statistics_tab about web_page.wp_char_count - all   | statistics_tab about web_page.wp_link_count - all   | statistics_tab about web_page.wp_image_count - all   | statistics_tab about web_page.wp_max_ad_count - all   | statistics_tab about web_returns.wr_returned_date_sk - all   | statistics_tab about web_returns.wr_returned_time_sk - all   | statistics_tab about web_returns.wr_item_sk - all   | statistics_tab about web_returns.wr_refunded_customer_sk - all   | statistics_tab about web_returns.wr_refunded_cdemo_sk - all   | statistics_tab about web_returns.wr_refunded_hdemo_sk - all   | statistics_tab about web_returns.wr_refunded_addr_sk - all   | statistics_tab about web_returns.wr_returning_customer_sk - all   | statistics_tab about web_returns.wr_returning_cdemo_sk - all   | statistics_tab about web_returns.wr_returning_hdemo_sk - all   | statistics_tab about web_returns.wr_returning_addr_sk - all   | statistics_tab about web_returns.wr_web_page_sk - all   | statistics_tab about web_returns.wr_reason_sk - all   | statistics_tab about web_returns.wr_order_number - all   | statistics_tab about web_returns.wr_return_quantity - all   | statistics_tab about web_returns.wr_return_amt - all   | statistics_tab about web_returns.wr_return_tax - all   | statistics_tab about web_returns.wr_return_amt_inc_tax - all   | statistics_tab about web_returns.wr_fee - all   | statistics_tab about web_returns.wr_return_ship_cost - all   | statistics_tab about web_returns.wr_refunded_cash - all   | statistics_tab about web_returns.wr_reversed_charge - all   | statistics_tab about web_returns.wr_account_credit - all   | statistics_tab about web_returns.wr_net_loss - all   | statistics_tab about web_sales.ws_sold_date_sk - all   | statistics_tab about web_sales.ws_sold_time_sk - all   | statistics_tab about web_sales.ws_ship_date_sk - all   | statistics_tab about web_sales.ws_item_sk - all   | statistics_tab about web_sales.ws_bill_customer_sk - all   | statistics_tab about web_sales.ws_bill_cdemo_sk - all   | statistics_tab about web_sales.ws_bill_hdemo_sk - all   | statistics_tab about web_sales.ws_bill_addr_sk - all   | statistics_tab about web_sales.ws_ship_customer_sk - all   | statistics_tab about web_sales.ws_ship_cdemo_sk - all   | statistics_tab about web_sales.ws_ship_hdemo_sk - all   | statistics_tab about web_sales.ws_ship_addr_sk - all   | statistics_tab about web_sales.ws_web_page_sk - all   | statistics_tab about web_sales.ws_web_site_sk - all   | statistics_tab about web_sales.ws_ship_mode_sk - all   | statistics_tab about web_sales.ws_warehouse_sk - all   | statistics_tab about web_sales.ws_promo_sk - all   | statistics_tab about web_sales.ws_order_number - all   | statistics_tab about web_sales.ws_quantity - all   | statistics_tab about web_sales.ws_wholesale_cost - all   | statistics_tab about web_sales.ws_list_price - all   | statistics_tab about web_sales.ws_sales_price - all   | statistics_tab about web_sales.ws_ext_discount_amt - all   | statistics_tab about web_sales.ws_ext_sales_price - all   | statistics_tab about web_sales.ws_ext_wholesale_cost - all   | statistics_tab about web_sales.ws_ext_list_price - all   | statistics_tab about web_sales.ws_ext_tax - all   | statistics_tab about web_sales.ws_coupon_amt - all   | statistics_tab about web_sales.ws_ext_ship_cost - all   | statistics_tab about web_sales.ws_net_paid - all   | statistics_tab about web_sales.ws_net_paid_inc_tax - all   | statistics_tab about web_sales.ws_net_paid_inc_ship - all   | statistics_tab about web_sales.ws_net_paid_inc_ship_tax - all   | statistics_tab about web_sales.ws_net_profit - all   | statistics_tab about web_site.web_site_sk - all   | statistics_tab about web_site.web_site_id - all   | statistics_tab about web_site.web_rec_start_date - all   | statistics_tab about web_site.web_rec_end_date - all   | statistics_tab about web_site.web_name - all   | statistics_tab about web_site.web_open_date_sk - all   | statistics_tab about web_site.web_close_date_sk - all   | statistics_tab about web_site.web_class - all   | statistics_tab about web_site.web_manager - all   | statistics_tab about web_site.web_mkt_id - all   | statistics_tab about web_site.web_mkt_class - all   | statistics_tab about web_site.web_mkt_desc - all   | statistics_tab about web_site.web_market_manager - all   | statistics_tab about web_site.web_company_id - all   | statistics_tab about web_site.web_company_name - all   | statistics_tab about web_site.web_street_number - all   | statistics_tab about web_site.web_street_name - all   | statistics_tab about web_site.web_street_type - all   | statistics_tab about web_site.web_suite_number - all   | statistics_tab about web_site.web_city - all   | statistics_tab about web_site.web_county - all   | statistics_tab about web_site.web_state - all   | statistics_tab about web_site.web_zip - all   | statistics_tab about web_site.web_country - all   | statistics_tab about web_site.web_gmt_offset - all   | statistics_tab about web_site.web_tax_percentage - all   | complete   |
|:-----------------|-------:|:-----------------------------------------------------------|:-----------------------------------------------------------|:-----------------------------------------------------------|:---------------------------------------------------------|:-----------------------------------------------------------|:---------------------------------------------------------|:-------------------------------------------------|:--------------------------------------------------|:------------------------------------------------------|:--------------------------------------------------|:--------------------------------------------------|:----------------------------------------------------|:---------------------------------------------------|:------------------------------------------------------|:-----------------------------------------------------|:-----------------------------------------------------------|:-----------------------------------------------------|:----------------------------------------------------------|:----------------------------------------------------|:---------------------------------------------------------|:----------------------------------------------------------|:--------------------------------------------------------|:--------------------------------------------------------|:---------------------------------------------------------|:-------------------------------------------------|:---------------------------------------------------|:--------------------------------------------------|:------------------------------------------------|:----------------------------------------------------|:-------------------------------------------------------|:-----------------------------------------------------------|:-------------------------------------------------------------|:-------------------------------------------------------------|:-----------------------------------------------------------|:---------------------------------------------------------|:--------------------------------------------------------|:------------------------------------------------------------|:-----------------------------------------------------------------|:---------------------------------------------------------|:--------------------------------------------------|:-----------------------------------------------------------------|:-----------------------------------------------------------------|:--------------------------------------------------------|:---------------------------------------------------------------------|:------------------------------------------------------------------|:------------------------------------------------------------------|:-----------------------------------------------------------------|:----------------------------------------------------------------------|:-------------------------------------------------------------------|:-------------------------------------------------------------------|:------------------------------------------------------------------|:---------------------------------------------------------------|:----------------------------------------------------------------|:-------------------------------------------------------------|:-------------------------------------------------------------|:----------------------------------------------------------|:-------------------------------------------------------------|:----------------------------------------------------------------|:--------------------------------------------------------------|:-----------------------------------------------------------|:-------------------------------------------------------------------|:----------------------------------------------------|:-----------------------------------------------------------------|:--------------------------------------------------------------|:----------------------------------------------------------------|:-------------------------------------------------------------|:---------------------------------------------------------|:-----------------------------------------------------------|:-----------------------------------------------------------|:-----------------------------------------------------------|:---------------------------------------------------------------|:------------------------------------------------------------|:------------------------------------------------------------|:-----------------------------------------------------------|:---------------------------------------------------------------|:------------------------------------------------------------|:------------------------------------------------------------|:-----------------------------------------------------------|:-------------------------------------------------------------|:--------------------------------------------------------------|:-----------------------------------------------------------|:-----------------------------------------------------------|:------------------------------------------------------|:-------------------------------------------------------|:-----------------------------------------------------------|:-------------------------------------------------------|:-------------------------------------------------------------|:---------------------------------------------------------|:----------------------------------------------------------|:---------------------------------------------------------------|:--------------------------------------------------------------|:-----------------------------------------------------------------|:-------------------------------------------------------------|:------------------------------------------------------|:---------------------------------------------------------|:------------------------------------------------------------|:-------------------------------------------------------|:---------------------------------------------------------------|:----------------------------------------------------------------|:--------------------------------------------------------------------|:---------------------------------------------------------|:----------------------------------------------------|:----------------------------------------------------|:---------------------------------------------------------|:---------------------------------------------------------|:--------------------------------------------------------|:-------------------------------------------------------------|:------------------------------------------------------------|:---------------------------------------------------|:---------------------------------------------------|:--------------------------------------------------|:------------------------------------------------------------|:--------------------------------------------------|:----------------------------------------------------|:---------------------------------------------------|:------------------------------------------------------|:----------------------------------------------|:------------------------------------------------------|:---------------------------------------------------------|:------------------------------------------------------------|:------------------------------------------------------------|:---------------------------------------------------------------|:-------------------------------------------------------------|:-------------------------------------------------------------|:--------------------------------------------------------------|:------------------------------------------------------|:--------------------------------------------------------|:-------------------------------------------------------|:-----------------------------------------------------|:---------------------------------------------------------|:------------------------------------------------------------|:---------------------------------------------------------------|:--------------------------------------------------------------|:-------------------------------------------------------------|:---------------------------------------------------------------------|:-----------------------------------------------------------------------|:------------------------------------------------------------------------|:--------------------------------------------------------------------|:----------------------------------------------------------------|:-------------------------------------------------------------------------|:------------------------------------------------------------------------|:------------------------------------------------|:------------------------------------------------|:---------------------------------------------|:--------------------------------------------------|:-------------------------------------------------|:----------------------------------------------------|:---------------------------------------------|:--------------------------------------------|:--------------------------------------------|:--------------------------------------------|:--------------------------------------------|:------------------------------------------------|:-------------------------------------------------------|:----------------------------------------------------|:-------------------------------------------------|:-----------------------------------------------------|:------------------------------------------------|:------------------------------------------------|:----------------------------------------------------------|:--------------------------------------------------|:-------------------------------------------------|:----------------------------------------------------|:----------------------------------------------------|:----------------------------------------------------|:-----------------------------------------------------|:------------------------------------------------------|:--------------------------------------------------------|:-----------------------------------------------------|:------------------------------------------------------|:----------------------------------------------------------|:----------------------------------------------------------|:-----------------------------------------------------------|:---------------------------------------------------------------|:----------------------------------------------------------------------|:---------------------------------------------------------------------|:-----------------------------------------------------------------|:---------------------------------------------------------------------|:-----------------------------------------------------------|:--------------------------------------------------------|:--------------------------------------------------------|:---------------------------------------------------|:---------------------------------------------------|:--------------------------------------------------------|:------------------------------------------------------------|:--------------------------------------------|:--------------------------------------------|:---------------------------------------------------|:-------------------------------------------------|:----------------------------------------------|:--------------------------------------------------|:---------------------------------------------------|:---------------------------------------------|:------------------------------------------|:---------------------------------------------|:------------------------------------------|:------------------------------------------------|:---------------------------------------------|:------------------------------------------------|:---------------------------------------------|:-----------------------------------------|:------------------------------------------------|:------------------------------------------|:------------------------------------------|:----------------------------------------------|:-----------------------------------------------|:-------------------------------------------------|:--------------------------------------------------|:--------------------------------------------------|:-------------------------------------------------------|:-----------------------------------------------------|:-------------------------------------------------|:----------------------------------------------|:---------------------------------------------------------|:----------------------------------------------------|:-------------------------------------------------------|:-------------------------------------------------------|:---------------------------------------------------------|:----------------------------------------------------|:-------------------------------------------------------|:-------------------------------------------------------|:-------------------------------------------------------|:------------------------------------------------------|:---------------------------------------------------------|:-------------------------------------------------|:---------------------------------------------------------|:------------------------------------------------|:------------------------------------------------|:--------------------------------------------------|:-------------------------------------------------------|:-------------------------------------------------------|:-----------------------------------------------|:-----------------------------------------------|:--------------------------------------------------|:---------------------------------------------------|:----------------------------------------------|:----------------------------------------------|:----------------------------------------------------|:--------------------------------------------------|:----------------------------------------------------|:------------------------------------------------|:------------------------------------------------------|:-------------------------------------------------|:-------------------------------------------|:---------------------------------------------|:-----------------------------------------------|:-----------------------------------------------------|:-------------------------------------------------|:----------------------------------------------------|:-------------------------------------------------|:---------------------------------------------------|:------------------------------------------------|:--------------------------------------------------|:---------------------------------------------------|:-------------------------------------------------|:-------------------------------------------------|:--------------------------------------------------|:------------------------------------------|:--------------------------------------------|:-------------------------------------------|:-----------------------------------------|:---------------------------------------------|:------------------------------------------------|:----------------------------------------------------|:---------------------------------------------------------------|:-------------------------------------------------------------|:------------------------------------------------------|:----------------------------------------------------------|:-------------------------------------------------------|:-------------------------------------------------------|:------------------------------------------------------|:-------------------------------------------------------|:--------------------------------------------------------|:------------------------------------------------------------|:--------------------------------------------------------------|:---------------------------------------------------------|:---------------------------------------------------------|:-----------------------------------------------------------------|:--------------------------------------------------|:---------------------------------------------------------------|:------------------------------------------------------------|:--------------------------------------------------------------|:-----------------------------------------------------------|:-------------------------------------------------------|:---------------------------------------------------------|:---------------------------------------------------------|:----------------------------------------------------|:--------------------------------------------------------|:-----------------------------------------------------|:-----------------------------------------------------|:----------------------------------------------------|:-----------------------------------------------------|:-----------------------------------------------------|:----------------------------------------------------------|:-----------------------------------------------------|:-----------------------------------------------------------|:-------------------------------------------------------|:--------------------------------------------------------|:-------------------------------------------------------------|:------------------------------------------------------------|:---------------------------------------------------------------|:-----------------------------------------------------------|:----------------------------------------------------|:-------------------------------------------------------|:-----------------------------------------------------|:-------------------------------------------------------------|:-------------------------------------------------------|:------------------------------------------------|:------------------------------------------------|:---------------------------------------------|:---------------------------------------------|:-----------------------------------------------|:-----------------------------------------------|:----------------------------------------------|:----------------------------------------------|:--------------------------------------------------|:--------------------------------------------------|:------------------------------------------------------|:------------------------------------------------------|:--------------------------------------------------------|:---------------------------------------------------------|:-------------------------------------------------------|:-----------------------------------------------------|:-----------------------------------------------------|:------------------------------------------------------|:----------------------------------------------|:------------------------------------------------|:-----------------------------------------------|:---------------------------------------------|:-------------------------------------------------|:----------------------------------------------------|:-----------------------------------------------------|:-----------------------------------------------------|:--------------------------------------------------------|:------------------------------------------------------|:----------------------------------------------------------|:--------------------------------------------------------|:------------------------------------------------------|:-----------------------------------------------------|:---------------------------------------------|:----------------------------------------------|:----------------------------------------------------|:----------------------------------------------------|:-----------------------------------------------------|:------------------------------------------------------|:-------------------------------------------------------------|:-------------------------------------------------------------|:----------------------------------------------------|:-----------------------------------------------------------------|:--------------------------------------------------------------|:--------------------------------------------------------------|:-------------------------------------------------------------|:------------------------------------------------------------------|:---------------------------------------------------------------|:---------------------------------------------------------------|:--------------------------------------------------------------|:--------------------------------------------------------|:------------------------------------------------------|:---------------------------------------------------------|:------------------------------------------------------------|:-------------------------------------------------------|:-------------------------------------------------------|:---------------------------------------------------------------|:------------------------------------------------|:-------------------------------------------------------------|:----------------------------------------------------------|:------------------------------------------------------------|:-----------------------------------------------------------|:-----------------------------------------------------|:-------------------------------------------------------|:-------------------------------------------------------|:-------------------------------------------------------|:--------------------------------------------------|:-----------------------------------------------------------|:--------------------------------------------------------|:--------------------------------------------------------|:-------------------------------------------------------|:-----------------------------------------------------------|:--------------------------------------------------------|:--------------------------------------------------------|:-------------------------------------------------------|:------------------------------------------------------|:------------------------------------------------------|:-------------------------------------------------------|:-------------------------------------------------------|:---------------------------------------------------|:-------------------------------------------------------|:---------------------------------------------------|:---------------------------------------------------------|:-----------------------------------------------------|:------------------------------------------------------|:-----------------------------------------------------------|:----------------------------------------------------------|:-------------------------------------------------------------|:---------------------------------------------------------|:--------------------------------------------------|:-----------------------------------------------------|:--------------------------------------------------------|:---------------------------------------------------|:-----------------------------------------------------------|:------------------------------------------------------------|:----------------------------------------------------------------|:-----------------------------------------------------|:--------------------------------------------------|:--------------------------------------------------|:---------------------------------------------------------|:-------------------------------------------------------|:-----------------------------------------------|:-------------------------------------------------------|:--------------------------------------------------------|:------------------------------------------------|:--------------------------------------------------|:-------------------------------------------------|:----------------------------------------------------|:---------------------------------------------------|:---------------------------------------------------------|:-----------------------------------------------------|:-------------------------------------------------------|:--------------------------------------------------------|:------------------------------------------------------|:------------------------------------------------------|:-------------------------------------------------------|:-----------------------------------------------|:-------------------------------------------------|:------------------------------------------------|:----------------------------------------------|:--------------------------------------------------|:-----------------------------------------------------|:---------------------------------------------------------|:-----------|
| postgresql-1-1-1 |      1 | 1/1                                                        | 1/1                                                        | 1/1                                                        | 1/1                                                      | 1/1                                                        | 1/1                                                      | 1/1                                              | 1/1                                               | 1/1                                                   | 1/1                                               | 1/1                                               | 1/1                                                 | 1/1                                                | 1/1                                                   | 1/1                                                  | 1/1                                                        | 1/1                                                  | 1/1                                                       | 1/1                                                 | 1/1                                                      | 1/1                                                       | 1/1                                                     | 1/1                                                     | 1/1                                                      | 1/1                                              | 1/1                                                | 1/1                                               | 1/1                                             | 1/1                                                 | 1/1                                                    | 1/1                                                        | 1/1                                                          | 1/1                                                          | 1/1                                                        | 1/1                                                      | 1/1                                                     | 1/1                                                         | 1/1                                                              | 1/1                                                      | 1/1                                               | 1/1                                                              | 1/1                                                              | 1/1                                                     | 1/1                                                                  | 1/1                                                               | 1/1                                                               | 1/1                                                              | 1/1                                                                   | 1/1                                                                | 1/1                                                                | 1/1                                                               | 1/1                                                            | 1/1                                                             | 1/1                                                          | 1/1                                                          | 1/1                                                       | 1/1                                                          | 1/1                                                             | 1/1                                                           | 1/1                                                        | 1/1                                                                | 1/1                                                 | 1/1                                                              | 1/1                                                           | 1/1                                                             | 1/1                                                          | 1/1                                                      | 1/1                                                        | 1/1                                                        | 1/1                                                        | 1/1                                                            | 1/1                                                         | 1/1                                                         | 1/1                                                        | 1/1                                                            | 1/1                                                         | 1/1                                                         | 1/1                                                        | 1/1                                                          | 1/1                                                           | 1/1                                                        | 1/1                                                        | 1/1                                                   | 1/1                                                    | 1/1                                                        | 1/1                                                    | 1/1                                                          | 1/1                                                      | 1/1                                                       | 1/1                                                            | 1/1                                                           | 1/1                                                              | 1/1                                                          | 1/1                                                   | 1/1                                                      | 1/1                                                         | 1/1                                                    | 1/1                                                            | 1/1                                                             | 1/1                                                                 | 1/1                                                      | 1/1                                                 | 1/1                                                 | 1/1                                                      | 1/1                                                      | 1/1                                                     | 1/1                                                          | 1/1                                                         | 1/1                                                | 1/1                                                | 1/1                                               | 1/1                                                         | 1/1                                               | 1/1                                                 | 1/1                                                | 1/1                                                   | 1/1                                           | 1/1                                                   | 1/1                                                      | 1/1                                                         | 1/1                                                         | 1/1                                                            | 1/1                                                          | 1/1                                                          | 1/1                                                           | 1/1                                                   | 1/1                                                     | 1/1                                                    | 1/1                                                  | 1/1                                                      | 1/1                                                         | 1/1                                                            | 1/1                                                           | 1/1                                                          | 1/1                                                                  | 1/1                                                                    | 1/1                                                                     | 1/1                                                                 | 1/1                                                             | 1/1                                                                      | 1/1                                                                     | 1/1                                             | 1/1                                             | 1/1                                          | 1/1                                               | 1/1                                              | 1/1                                                 | 1/1                                          | 1/1                                         | 1/1                                         | 1/1                                         | 1/1                                         | 1/1                                             | 1/1                                                    | 1/1                                                 | 1/1                                              | 1/1                                                  | 1/1                                             | 1/1                                             | 1/1                                                       | 1/1                                               | 1/1                                              | 1/1                                                 | 1/1                                                 | 1/1                                                 | 1/1                                                  | 1/1                                                   | 1/1                                                     | 1/1                                                  | 1/1                                                   | 1/1                                                       | 1/1                                                       | 1/1                                                        | 1/1                                                            | 1/1                                                                   | 1/1                                                                  | 1/1                                                              | 1/1                                                                  | 1/1                                                        | 1/1                                                     | 1/1                                                     | 1/1                                                | 1/1                                                | 1/1                                                     | 1/1                                                         | 1/1                                         | 1/1                                         | 1/1                                                | 1/1                                              | 1/1                                           | 1/1                                               | 1/1                                                | 1/1                                          | 1/1                                       | 1/1                                          | 1/1                                       | 1/1                                             | 1/1                                          | 1/1                                             | 1/1                                          | 1/1                                      | 1/1                                             | 1/1                                       | 1/1                                       | 1/1                                           | 1/1                                            | 1/1                                              | 1/1                                               | 1/1                                               | 1/1                                                    | 1/1                                                  | 1/1                                              | 1/1                                           | 1/1                                                      | 1/1                                                 | 1/1                                                    | 1/1                                                    | 1/1                                                      | 1/1                                                 | 1/1                                                    | 1/1                                                    | 1/1                                                    | 1/1                                                   | 1/1                                                      | 1/1                                              | 1/1                                                      | 1/1                                             | 1/1                                             | 1/1                                               | 1/1                                                    | 1/1                                                    | 1/1                                            | 1/1                                            | 1/1                                               | 1/1                                                | 1/1                                           | 1/1                                           | 1/1                                                 | 1/1                                               | 1/1                                                 | 1/1                                             | 1/1                                                   | 1/1                                              | 1/1                                        | 1/1                                          | 1/1                                            | 1/1                                                  | 1/1                                              | 1/1                                                 | 1/1                                              | 1/1                                                | 1/1                                             | 1/1                                               | 1/1                                                | 1/1                                              | 1/1                                              | 1/1                                               | 1/1                                       | 1/1                                         | 1/1                                        | 1/1                                      | 1/1                                          | 1/1                                             | 1/1                                                 | 1/1                                                            | 1/1                                                          | 1/1                                                   | 1/1                                                       | 1/1                                                    | 1/1                                                    | 1/1                                                   | 1/1                                                    | 1/1                                                     | 1/1                                                         | 1/1                                                           | 1/1                                                      | 1/1                                                      | 1/1                                                              | 1/1                                               | 1/1                                                            | 1/1                                                         | 1/1                                                           | 1/1                                                        | 1/1                                                    | 1/1                                                      | 1/1                                                      | 1/1                                                 | 1/1                                                     | 1/1                                                  | 1/1                                                  | 1/1                                                 | 1/1                                                  | 1/1                                                  | 1/1                                                       | 1/1                                                  | 1/1                                                        | 1/1                                                    | 1/1                                                     | 1/1                                                          | 1/1                                                         | 1/1                                                            | 1/1                                                        | 1/1                                                 | 1/1                                                    | 1/1                                                  | 1/1                                                          | 1/1                                                    | 1/1                                             | 1/1                                             | 1/1                                          | 1/1                                          | 1/1                                            | 1/1                                            | 1/1                                           | 1/1                                           | 1/1                                               | 1/1                                               | 1/1                                                   | 1/1                                                   | 1/1                                                     | 1/1                                                      | 1/1                                                    | 1/1                                                  | 1/1                                                  | 1/1                                                   | 1/1                                           | 1/1                                             | 1/1                                            | 1/1                                          | 1/1                                              | 1/1                                                 | 1/1                                                  | 1/1                                                  | 1/1                                                     | 1/1                                                   | 1/1                                                       | 1/1                                                     | 1/1                                                   | 1/1                                                  | 1/1                                          | 1/1                                           | 1/1                                                 | 1/1                                                 | 1/1                                                  | 1/1                                                   | 1/1                                                          | 1/1                                                          | 1/1                                                 | 1/1                                                              | 1/1                                                           | 1/1                                                           | 1/1                                                          | 1/1                                                               | 1/1                                                            | 1/1                                                            | 1/1                                                           | 1/1                                                     | 1/1                                                   | 1/1                                                      | 1/1                                                         | 1/1                                                    | 1/1                                                    | 1/1                                                            | 1/1                                             | 1/1                                                          | 1/1                                                       | 1/1                                                         | 1/1                                                        | 1/1                                                  | 1/1                                                    | 1/1                                                    | 1/1                                                    | 1/1                                               | 1/1                                                        | 1/1                                                     | 1/1                                                     | 1/1                                                    | 1/1                                                        | 1/1                                                     | 1/1                                                     | 1/1                                                    | 1/1                                                   | 1/1                                                   | 1/1                                                    | 1/1                                                    | 1/1                                                | 1/1                                                    | 1/1                                                | 1/1                                                      | 1/1                                                  | 1/1                                                   | 1/1                                                        | 1/1                                                       | 1/1                                                          | 1/1                                                      | 1/1                                               | 1/1                                                  | 1/1                                                     | 1/1                                                | 1/1                                                        | 1/1                                                         | 1/1                                                             | 1/1                                                  | 1/1                                               | 1/1                                               | 1/1                                                      | 1/1                                                    | 1/1                                            | 1/1                                                    | 1/1                                                     | 1/1                                             | 1/1                                               | 1/1                                              | 1/1                                                 | 1/1                                                | 1/1                                                      | 1/1                                                  | 1/1                                                    | 1/1                                                     | 1/1                                                   | 1/1                                                   | 1/1                                                    | 1/1                                            | 1/1                                              | 1/1                                             | 1/1                                           | 1/1                                               | 1/1                                                  | 1/1                                                      | yes        |
| postgresql-1-1-2 |      1 | 1/1                                                        | 1/1                                                        | 1/1                                                        | 1/1                                                      | 1/1                                                        | 1/1                                                      | 1/1                                              | 1/1                                               | 1/1                                                   | 1/1                                               | 1/1                                               | 1/1                                                 | 1/1                                                | 1/1                                                   | 1/1                                                  | 1/1                                                        | 1/1                                                  | 1/1                                                       | 1/1                                                 | 1/1                                                      | 1/1                                                       | 1/1                                                     | 1/1                                                     | 1/1                                                      | 1/1                                              | 1/1                                                | 1/1                                               | 1/1                                             | 1/1                                                 | 1/1                                                    | 1/1                                                        | 1/1                                                          | 1/1                                                          | 1/1                                                        | 1/1                                                      | 1/1                                                     | 1/1                                                         | 1/1                                                              | 1/1                                                      | 1/1                                               | 1/1                                                              | 1/1                                                              | 1/1                                                     | 1/1                                                                  | 1/1                                                               | 1/1                                                               | 1/1                                                              | 1/1                                                                   | 1/1                                                                | 1/1                                                                | 1/1                                                               | 1/1                                                            | 1/1                                                             | 1/1                                                          | 1/1                                                          | 1/1                                                       | 1/1                                                          | 1/1                                                             | 1/1                                                           | 1/1                                                        | 1/1                                                                | 1/1                                                 | 1/1                                                              | 1/1                                                           | 1/1                                                             | 1/1                                                          | 1/1                                                      | 1/1                                                        | 1/1                                                        | 1/1                                                        | 1/1                                                            | 1/1                                                         | 1/1                                                         | 1/1                                                        | 1/1                                                            | 1/1                                                         | 1/1                                                         | 1/1                                                        | 1/1                                                          | 1/1                                                           | 1/1                                                        | 1/1                                                        | 1/1                                                   | 1/1                                                    | 1/1                                                        | 1/1                                                    | 1/1                                                          | 1/1                                                      | 1/1                                                       | 1/1                                                            | 1/1                                                           | 1/1                                                              | 1/1                                                          | 1/1                                                   | 1/1                                                      | 1/1                                                         | 1/1                                                    | 1/1                                                            | 1/1                                                             | 1/1                                                                 | 1/1                                                      | 1/1                                                 | 1/1                                                 | 1/1                                                      | 1/1                                                      | 1/1                                                     | 1/1                                                          | 1/1                                                         | 1/1                                                | 1/1                                                | 1/1                                               | 1/1                                                         | 1/1                                               | 1/1                                                 | 1/1                                                | 1/1                                                   | 1/1                                           | 1/1                                                   | 1/1                                                      | 1/1                                                         | 1/1                                                         | 1/1                                                            | 1/1                                                          | 1/1                                                          | 1/1                                                           | 1/1                                                   | 1/1                                                     | 1/1                                                    | 1/1                                                  | 1/1                                                      | 1/1                                                         | 1/1                                                            | 1/1                                                           | 1/1                                                          | 1/1                                                                  | 1/1                                                                    | 1/1                                                                     | 1/1                                                                 | 1/1                                                             | 1/1                                                                      | 1/1                                                                     | 1/1                                             | 1/1                                             | 1/1                                          | 1/1                                               | 1/1                                              | 1/1                                                 | 1/1                                          | 1/1                                         | 1/1                                         | 1/1                                         | 1/1                                         | 1/1                                             | 1/1                                                    | 1/1                                                 | 1/1                                              | 1/1                                                  | 1/1                                             | 1/1                                             | 1/1                                                       | 1/1                                               | 1/1                                              | 1/1                                                 | 1/1                                                 | 1/1                                                 | 1/1                                                  | 1/1                                                   | 1/1                                                     | 1/1                                                  | 1/1                                                   | 1/1                                                       | 1/1                                                       | 1/1                                                        | 1/1                                                            | 1/1                                                                   | 1/1                                                                  | 1/1                                                              | 1/1                                                                  | 1/1                                                        | 1/1                                                     | 1/1                                                     | 1/1                                                | 1/1                                                | 1/1                                                     | 1/1                                                         | 1/1                                         | 1/1                                         | 1/1                                                | 1/1                                              | 1/1                                           | 1/1                                               | 1/1                                                | 1/1                                          | 1/1                                       | 1/1                                          | 1/1                                       | 1/1                                             | 1/1                                          | 1/1                                             | 1/1                                          | 1/1                                      | 1/1                                             | 1/1                                       | 1/1                                       | 1/1                                           | 1/1                                            | 1/1                                              | 1/1                                               | 1/1                                               | 1/1                                                    | 1/1                                                  | 1/1                                              | 1/1                                           | 1/1                                                      | 1/1                                                 | 1/1                                                    | 1/1                                                    | 1/1                                                      | 1/1                                                 | 1/1                                                    | 1/1                                                    | 1/1                                                    | 1/1                                                   | 1/1                                                      | 1/1                                              | 1/1                                                      | 1/1                                             | 1/1                                             | 1/1                                               | 1/1                                                    | 1/1                                                    | 1/1                                            | 1/1                                            | 1/1                                               | 1/1                                                | 1/1                                           | 1/1                                           | 1/1                                                 | 1/1                                               | 1/1                                                 | 1/1                                             | 1/1                                                   | 1/1                                              | 1/1                                        | 1/1                                          | 1/1                                            | 1/1                                                  | 1/1                                              | 1/1                                                 | 1/1                                              | 1/1                                                | 1/1                                             | 1/1                                               | 1/1                                                | 1/1                                              | 1/1                                              | 1/1                                               | 1/1                                       | 1/1                                         | 1/1                                        | 1/1                                      | 1/1                                          | 1/1                                             | 1/1                                                 | 1/1                                                            | 1/1                                                          | 1/1                                                   | 1/1                                                       | 1/1                                                    | 1/1                                                    | 1/1                                                   | 1/1                                                    | 1/1                                                     | 1/1                                                         | 1/1                                                           | 1/1                                                      | 1/1                                                      | 1/1                                                              | 1/1                                               | 1/1                                                            | 1/1                                                         | 1/1                                                           | 1/1                                                        | 1/1                                                    | 1/1                                                      | 1/1                                                      | 1/1                                                 | 1/1                                                     | 1/1                                                  | 1/1                                                  | 1/1                                                 | 1/1                                                  | 1/1                                                  | 1/1                                                       | 1/1                                                  | 1/1                                                        | 1/1                                                    | 1/1                                                     | 1/1                                                          | 1/1                                                         | 1/1                                                            | 1/1                                                        | 1/1                                                 | 1/1                                                    | 1/1                                                  | 1/1                                                          | 1/1                                                    | 1/1                                             | 1/1                                             | 1/1                                          | 1/1                                          | 1/1                                            | 1/1                                            | 1/1                                           | 1/1                                           | 1/1                                               | 1/1                                               | 1/1                                                   | 1/1                                                   | 1/1                                                     | 1/1                                                      | 1/1                                                    | 1/1                                                  | 1/1                                                  | 1/1                                                   | 1/1                                           | 1/1                                             | 1/1                                            | 1/1                                          | 1/1                                              | 1/1                                                 | 1/1                                                  | 1/1                                                  | 1/1                                                     | 1/1                                                   | 1/1                                                       | 1/1                                                     | 1/1                                                   | 1/1                                                  | 1/1                                          | 1/1                                           | 1/1                                                 | 1/1                                                 | 1/1                                                  | 1/1                                                   | 1/1                                                          | 1/1                                                          | 1/1                                                 | 1/1                                                              | 1/1                                                           | 1/1                                                           | 1/1                                                          | 1/1                                                               | 1/1                                                            | 1/1                                                            | 1/1                                                           | 1/1                                                     | 1/1                                                   | 1/1                                                      | 1/1                                                         | 1/1                                                    | 1/1                                                    | 1/1                                                            | 1/1                                             | 1/1                                                          | 1/1                                                       | 1/1                                                         | 1/1                                                        | 1/1                                                  | 1/1                                                    | 1/1                                                    | 1/1                                                    | 1/1                                               | 1/1                                                        | 1/1                                                     | 1/1                                                     | 1/1                                                    | 1/1                                                        | 1/1                                                     | 1/1                                                     | 1/1                                                    | 1/1                                                   | 1/1                                                   | 1/1                                                    | 1/1                                                    | 1/1                                                | 1/1                                                    | 1/1                                                | 1/1                                                      | 1/1                                                  | 1/1                                                   | 1/1                                                        | 1/1                                                       | 1/1                                                          | 1/1                                                      | 1/1                                               | 1/1                                                  | 1/1                                                     | 1/1                                                | 1/1                                                        | 1/1                                                         | 1/1                                                             | 1/1                                                  | 1/1                                               | 1/1                                               | 1/1                                                      | 1/1                                                    | 1/1                                            | 1/1                                                    | 1/1                                                     | 1/1                                             | 1/1                                               | 1/1                                              | 1/1                                                 | 1/1                                                | 1/1                                                      | 1/1                                                  | 1/1                                                    | 1/1                                                     | 1/1                                                   | 1/1                                                   | 1/1                                                    | 1/1                                            | 1/1                                              | 1/1                                             | 1/1                                           | 1/1                                               | 1/1                                                  | 1/1                                                      | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                                                |   postgresql-1-1-1-1-1 |   postgresql-1-1-2-1-1 |
|:-----------------------------------------------------------------------|-----------------------:|-----------------------:|
| statistics_tab about call_center.cc_call_center_sk - all               |                 206.02 |                  95.99 |
| statistics_tab about call_center.cc_call_center_id - all               |                   4.83 |                   1.69 |
| statistics_tab about call_center.cc_rec_start_date - all               |                   1.68 |                   1.47 |
| statistics_tab about call_center.cc_rec_end_date - all                 |                   2.05 |                   1.11 |
| statistics_tab about call_center.cc_closed_date_sk - all               |                   1.73 |                   0.96 |
| statistics_tab about call_center.cc_open_date_sk - all                 |                   1.44 |                   0.84 |
| statistics_tab about call_center.cc_name - all                         |                   1.60 |                   1.35 |
| statistics_tab about call_center.cc_class - all                        |                   1.58 |                   1.07 |
| statistics_tab about call_center.cc_employees - all                    |                   1.58 |                   0.89 |
| statistics_tab about call_center.cc_sq_ft - all                        |                   1.48 |                   0.94 |
| statistics_tab about call_center.cc_hours - all                        |                   1.80 |                   0.99 |
| statistics_tab about call_center.cc_manager - all                      |                   2.04 |                   1.04 |
| statistics_tab about call_center.cc_mkt_id - all                       |                   1.86 |                   0.92 |
| statistics_tab about call_center.cc_mkt_class - all                    |                   1.62 |                   1.14 |
| statistics_tab about call_center.cc_mkt_desc - all                     |                   3.37 |                   1.06 |
| statistics_tab about call_center.cc_market_manager - all               |                   1.72 |                   1.27 |
| statistics_tab about call_center.cc_division - all                     |                   1.35 |                   1.06 |
| statistics_tab about call_center.cc_division_name - all                |                   1.61 |                   1.20 |
| statistics_tab about call_center.cc_company - all                      |                   1.63 |                   1.39 |
| statistics_tab about call_center.cc_company_name - all                 |                   1.63 |                   1.27 |
| statistics_tab about call_center.cc_street_number - all                |                   1.39 |                   1.24 |
| statistics_tab about call_center.cc_street_name - all                  |                   1.56 |                   1.16 |
| statistics_tab about call_center.cc_street_type - all                  |                   1.29 |                   1.09 |
| statistics_tab about call_center.cc_suite_number - all                 |                   2.06 |                   1.26 |
| statistics_tab about call_center.cc_city - all                         |                   1.72 |                   1.27 |
| statistics_tab about call_center.cc_county - all                       |                   1.33 |                   1.23 |
| statistics_tab about call_center.cc_state - all                        |                   1.37 |                   1.23 |
| statistics_tab about call_center.cc_zip - all                          |                   1.53 |                   1.22 |
| statistics_tab about call_center.cc_country - all                      |                   1.29 |                   1.18 |
| statistics_tab about call_center.cc_gmt_offset - all                   |                   2.64 |                   1.39 |
| statistics_tab about call_center.cc_tax_percentage - all               |                   1.15 |                   1.08 |
| statistics_tab about catalog_page.cp_catalog_page_sk - all             |                  30.43 |                   5.07 |
| statistics_tab about catalog_page.cp_catalog_page_id - all             |                  23.88 |                  12.61 |
| statistics_tab about catalog_page.cp_start_date_sk - all               |                   4.62 |                   2.83 |
| statistics_tab about catalog_page.cp_end_date_sk - all                 |                   4.68 |                   2.86 |
| statistics_tab about catalog_page.cp_department - all                  |                   6.05 |                   3.77 |
| statistics_tab about catalog_page.cp_catalog_number - all              |                   5.69 |                   2.80 |
| statistics_tab about catalog_page.cp_catalog_page_number - all         |                   3.21 |                   3.08 |
| statistics_tab about catalog_page.cp_description - all                 |                  16.82 |                  13.15 |
| statistics_tab about catalog_page.cp_type - all                        |                   4.96 |                   3.98 |
| statistics_tab about catalog_returns.cr_returned_date_sk - all         |                9818.06 |                 642.51 |
| statistics_tab about catalog_returns.cr_returned_time_sk - all         |                 342.10 |                 308.20 |
| statistics_tab about catalog_returns.cr_item_sk - all                  |                 779.70 |                 737.38 |
| statistics_tab about catalog_returns.cr_refunded_customer_sk - all     |                 344.19 |                 318.44 |
| statistics_tab about catalog_returns.cr_refunded_cdemo_sk - all        |                 329.49 |                 315.94 |
| statistics_tab about catalog_returns.cr_refunded_hdemo_sk - all        |                 310.54 |                 260.37 |
| statistics_tab about catalog_returns.cr_refunded_addr_sk - all         |                 327.57 |                 300.92 |
| statistics_tab about catalog_returns.cr_returning_customer_sk - all    |                 838.67 |                 710.55 |
| statistics_tab about catalog_returns.cr_returning_cdemo_sk - all       |                 352.98 |                 327.59 |
| statistics_tab about catalog_returns.cr_returning_hdemo_sk - all       |                 363.24 |                 267.04 |
| statistics_tab about catalog_returns.cr_returning_addr_sk - all        |                 331.43 |                 307.71 |
| statistics_tab about catalog_returns.cr_call_center_sk - all           |                 268.42 |                 255.46 |
| statistics_tab about catalog_returns.cr_catalog_page_sk - all          |                 281.17 |                 266.34 |
| statistics_tab about catalog_returns.cr_ship_mode_sk - all             |                 304.09 |                 266.30 |
| statistics_tab about catalog_returns.cr_warehouse_sk - all             |                 572.92 |                 464.40 |
| statistics_tab about catalog_returns.cr_reason_sk - all                |                 322.25 |                 268.55 |
| statistics_tab about catalog_returns.cr_order_number - all             |                 440.82 |                 295.07 |
| statistics_tab about catalog_returns.cr_return_quantity - all          |                 364.55 |                 458.32 |
| statistics_tab about catalog_returns.cr_return_amount - all            |                 585.81 |                 483.46 |
| statistics_tab about catalog_returns.cr_return_tax - all               |                 544.69 |                 439.69 |
| statistics_tab about catalog_returns.cr_return_amt_inc_tax - all       |                 573.66 |                 486.12 |
| statistics_tab about catalog_returns.cr_fee - all                      |                 504.36 |                 446.66 |
| statistics_tab about catalog_returns.cr_return_ship_cost - all         |                 520.76 |                 472.45 |
| statistics_tab about catalog_returns.cr_refunded_cash - all            |                 514.50 |                 494.90 |
| statistics_tab about catalog_returns.cr_reversed_charge - all          |                 506.02 |                 482.19 |
| statistics_tab about catalog_returns.cr_store_credit - all             |                 588.22 |                 503.79 |
| statistics_tab about catalog_returns.cr_net_loss - all                 |                 535.87 |                 512.61 |
| statistics_tab about catalog_sales.cs_sold_date_sk - all               |               39489.46 |                2972.81 |
| statistics_tab about catalog_sales.cs_sold_time_sk - all               |                2403.12 |                2380.95 |
| statistics_tab about catalog_sales.cs_ship_date_sk - all               |                3134.12 |                2561.13 |
| statistics_tab about catalog_sales.cs_bill_customer_sk - all           |                4378.82 |                4579.89 |
| statistics_tab about catalog_sales.cs_bill_cdemo_sk - all              |                2625.41 |                2475.97 |
| statistics_tab about catalog_sales.cs_bill_hdemo_sk - all              |                2161.96 |                2259.49 |
| statistics_tab about catalog_sales.cs_bill_addr_sk - all               |                2473.66 |                2369.99 |
| statistics_tab about catalog_sales.cs_ship_customer_sk - all           |                4674.16 |                4100.81 |
| statistics_tab about catalog_sales.cs_ship_cdemo_sk - all              |                2600.11 |                2683.39 |
| statistics_tab about catalog_sales.cs_ship_hdemo_sk - all              |                2264.54 |                2185.99 |
| statistics_tab about catalog_sales.cs_ship_addr_sk - all               |                4388.93 |                3982.29 |
| statistics_tab about catalog_sales.cs_call_center_sk - all             |                3878.24 |                3714.08 |
| statistics_tab about catalog_sales.cs_catalog_page_sk - all            |                2395.21 |                2499.68 |
| statistics_tab about catalog_sales.cs_ship_mode_sk - all               |                2366.74 |                2551.36 |
| statistics_tab about catalog_sales.cs_warehouse_sk - all               |                5395.93 |                4947.33 |
| statistics_tab about catalog_sales.cs_item_sk - all                    |                9768.14 |                9645.47 |
| statistics_tab about catalog_sales.cs_promo_sk - all                   |                8837.87 |                8354.36 |
| statistics_tab about catalog_sales.cs_order_number - all               |                5036.42 |                3593.40 |
| statistics_tab about catalog_sales.cs_quantity - all                   |                2564.71 |                2477.96 |
| statistics_tab about catalog_sales.cs_wholesale_cost - all             |                4108.46 |                4091.47 |
| statistics_tab about catalog_sales.cs_list_price - all                 |                4391.94 |                4518.47 |
| statistics_tab about catalog_sales.cs_sales_price - all                |                4595.26 |                4067.94 |
| statistics_tab about catalog_sales.cs_ext_discount_amt - all           |                4752.34 |                4763.35 |
| statistics_tab about catalog_sales.cs_ext_sales_price - all            |                5099.23 |                4957.31 |
| statistics_tab about catalog_sales.cs_ext_wholesale_cost - all         |                4510.18 |                4499.00 |
| statistics_tab about catalog_sales.cs_ext_list_price - all             |                5310.28 |                5470.26 |
| statistics_tab about catalog_sales.cs_ext_tax - all                    |                4308.63 |                4189.48 |
| statistics_tab about catalog_sales.cs_coupon_amt - all                 |                3911.96 |                3779.03 |
| statistics_tab about catalog_sales.cs_ext_ship_cost - all              |                4676.83 |                4602.82 |
| statistics_tab about catalog_sales.cs_net_paid - all                   |                4804.53 |                4841.99 |
| statistics_tab about catalog_sales.cs_net_paid_inc_tax - all           |                4821.10 |                4818.24 |
| statistics_tab about catalog_sales.cs_net_paid_inc_ship - all          |                5236.82 |                5119.62 |
| statistics_tab about catalog_sales.cs_net_paid_inc_ship_tax - all      |                5169.27 |                5201.88 |
| statistics_tab about catalog_sales.cs_net_profit - all                 |                4727.42 |                4742.15 |
| statistics_tab about customer.c_customer_sk - all                      |                 623.98 |                 171.98 |
| statistics_tab about customer.c_customer_id - all                      |                 623.95 |                 694.77 |
| statistics_tab about customer.c_current_cdemo_sk - all                 |                 426.09 |                 277.84 |
| statistics_tab about customer.c_current_hdemo_sk - all                 |                 109.11 |                 110.89 |
| statistics_tab about customer.c_current_addr_sk - all                  |                 245.78 |                 232.46 |
| statistics_tab about customer.c_first_shipto_date_sk - all             |                  99.34 |                 100.89 |
| statistics_tab about customer.c_first_sales_date_sk - all              |                  94.35 |                  99.89 |
| statistics_tab about customer.c_salutation - all                       |                 116.09 |                 128.77 |
| statistics_tab about customer.c_first_name - all                       |                 167.49 |                 177.06 |
| statistics_tab about customer.c_last_name - all                        |                 183.97 |                 195.39 |
| statistics_tab about customer.c_preferred_cust_flag - all              |                 100.03 |                 114.46 |
| statistics_tab about customer.c_birth_day - all                        |                  84.50 |                  88.82 |
| statistics_tab about customer.c_birth_month - all                      |                  82.02 |                  91.16 |
| statistics_tab about customer.c_birth_year - all                       |                  87.80 |                  99.07 |
| statistics_tab about customer.c_birth_country - all                    |                 184.82 |                 200.81 |
| statistics_tab about customer.c_login - all                            |                  80.30 |                  80.84 |
| statistics_tab about customer.c_email_address - all                    |                 674.32 |                 721.54 |
| statistics_tab about customer.c_last_review_date - all                 |                 161.40 |                 174.50 |
| statistics_tab about customer_address.ca_address_sk - all              |                 261.11 |                  62.57 |
| statistics_tab about customer_address.ca_address_id - all              |                 269.86 |                 273.55 |
| statistics_tab about customer_address.ca_street_number - all           |                  75.68 |                  73.07 |
| statistics_tab about customer_address.ca_street_name - all             |                  75.92 |                  76.27 |
| statistics_tab about customer_address.ca_street_type - all             |                  65.17 |                  64.40 |
| statistics_tab about customer_address.ca_suite_number - all            |                  63.45 |                  65.21 |
| statistics_tab about customer_address.ca_city - all                    |                  65.36 |                  67.69 |
| statistics_tab about customer_address.ca_county - all                  |                  90.06 |                  85.39 |
| statistics_tab about customer_address.ca_state - all                   |                  58.67 |                  57.61 |
| statistics_tab about customer_address.ca_zip - all                     |                  75.30 |                  72.35 |
| statistics_tab about customer_address.ca_country - all                 |                  55.43 |                  52.84 |
| statistics_tab about customer_address.ca_gmt_offset - all              |                  55.63 |                  55.25 |
| statistics_tab about customer_address.ca_location_type - all           |                  68.92 |                  66.49 |
| statistics_tab about customer_demographics.cd_demo_sk - all            |                1908.61 |                 436.63 |
| statistics_tab about customer_demographics.cd_gender - all             |                 329.49 |                 315.37 |
| statistics_tab about customer_demographics.cd_marital_status - all     |                 324.85 |                 337.70 |
| statistics_tab about customer_demographics.cd_education_status - all   |                 424.25 |                 419.69 |
| statistics_tab about customer_demographics.cd_purchase_estimate - all  |                 298.67 |                 322.57 |
| statistics_tab about customer_demographics.cd_credit_rating - all      |                 393.19 |                 399.79 |
| statistics_tab about customer_demographics.cd_dep_count - all          |                 312.66 |                 321.62 |
| statistics_tab about customer_demographics.cd_dep_employed_count - all |                 314.06 |                 309.61 |
| statistics_tab about customer_demographics.cd_dep_college_count - all  |                 310.41 |                 316.11 |
| statistics_tab about date_dim.d_date_sk - all                          |                  77.62 |                  18.10 |
| statistics_tab about date_dim.d_date_id - all                          |                  68.92 |                  73.43 |
| statistics_tab about date_dim.d_date - all                             |                  39.67 |                  40.70 |
| statistics_tab about date_dim.d_month_seq - all                        |                  10.46 |                  10.25 |
| statistics_tab about date_dim.d_week_seq - all                         |                  10.46 |                  10.59 |
| statistics_tab about date_dim.d_quarter_seq - all                      |                  10.12 |                  10.80 |
| statistics_tab about date_dim.d_year - all                             |                  18.08 |                  42.33 |
| statistics_tab about date_dim.d_dow - all                              |                  10.52 |                  17.60 |
| statistics_tab about date_dim.d_moy - all                              |                  10.72 |                  18.61 |
| statistics_tab about date_dim.d_dom - all                              |                  11.20 |                  12.75 |
| statistics_tab about date_dim.d_qoy - all                              |                  10.77 |                  11.09 |
| statistics_tab about date_dim.d_fy_year - all                          |                  10.62 |                  10.82 |
| statistics_tab about date_dim.d_fy_quarter_seq - all                   |                  10.72 |                  11.46 |
| statistics_tab about date_dim.d_fy_week_seq - all                      |                  11.02 |                  13.18 |
| statistics_tab about date_dim.d_day_name - all                         |                  19.20 |                  20.16 |
| statistics_tab about date_dim.d_quarter_name - all                     |                  17.93 |                  18.95 |
| statistics_tab about date_dim.d_holiday - all                          |                  17.26 |                  19.29 |
| statistics_tab about date_dim.d_weekend - all                          |                  17.88 |                  18.02 |
| statistics_tab about date_dim.d_following_holiday - all                |                  66.83 |                  19.68 |
| statistics_tab about date_dim.d_first_dom - all                        |                  39.42 |                  12.66 |
| statistics_tab about date_dim.d_last_dom - all                         |                  29.17 |                  14.51 |
| statistics_tab about date_dim.d_same_day_ly - all                      |                  13.09 |                  17.13 |
| statistics_tab about date_dim.d_same_day_lq - all                      |                  12.92 |                  13.80 |
| statistics_tab about date_dim.d_current_day - all                      |                  20.00 |                  20.69 |
| statistics_tab about date_dim.d_current_week - all                     |                  20.96 |                  20.39 |
| statistics_tab about date_dim.d_current_month - all                    |                  21.38 |                  21.72 |
| statistics_tab about date_dim.d_current_quarter - all                  |                  21.41 |                  21.04 |
| statistics_tab about date_dim.d_current_year - all                     |                  21.39 |                  21.35 |
| statistics_tab about dbgen_version.dv_version - all                    |                   3.15 |                   1.21 |
| statistics_tab about dbgen_version.dv_create_date - all                |                   1.29 |                   1.00 |
| statistics_tab about dbgen_version.dv_create_time - all                |                   1.80 |                   1.40 |
| statistics_tab about dbgen_version.dv_cmdline_args - all               |                   1.08 |                   0.90 |
| statistics_tab about household_demographics.hd_demo_sk - all           |                  11.20 |                   2.54 |
| statistics_tab about household_demographics.hd_income_band_sk - all    |                   2.32 |                   2.12 |
| statistics_tab about household_demographics.hd_buy_potential - all     |                   2.77 |                   2.89 |
| statistics_tab about household_demographics.hd_dep_count - all         |                   2.06 |                   2.07 |
| statistics_tab about household_demographics.hd_vehicle_count - all     |                   2.04 |                  12.88 |
| statistics_tab about income_band.ib_income_band_sk - all               |                   2.91 |                   1.56 |
| statistics_tab about income_band.ib_lower_bound - all                  |                   1.24 |                   8.96 |
| statistics_tab about income_band.ib_upper_bound - all                  |                   0.92 |                   1.09 |
| statistics_tab about inventory.inv_date_sk - all                       |              114627.43 |               20762.32 |
| statistics_tab about inventory.inv_item_sk - all                       |               52776.36 |               50083.95 |
| statistics_tab about inventory.inv_warehouse_sk - all                  |               22310.56 |               19968.77 |
| statistics_tab about inventory.inv_quantity_on_hand - all              |               22379.39 |               22862.42 |
| statistics_tab about item.i_item_sk - all                              |                 269.25 |                  46.03 |
| statistics_tab about item.i_item_id - all                              |                  88.16 |                  98.37 |
| statistics_tab about item.i_rec_start_date - all                       |                  30.37 |                  33.49 |
| statistics_tab about item.i_rec_end_date - all                         |                  24.96 |                  33.35 |
| statistics_tab about item.i_item_desc - all                            |                 118.28 |                 122.41 |
| statistics_tab about item.i_current_price - all                        |                  36.54 |                  55.18 |
| statistics_tab about item.i_wholesale_cost - all                       |                  37.16 |                  74.48 |
| statistics_tab about item.i_brand_id - all                             |                  24.28 |                  72.08 |
| statistics_tab about item.i_brand - all                                |                 108.91 |                  89.46 |
| statistics_tab about item.i_class_id - all                             |                  27.78 |                  21.99 |
| statistics_tab about item.i_class - all                                |                  68.93 |                  62.52 |
| statistics_tab about item.i_category_id - all                          |                  28.30 |                  23.59 |
| statistics_tab about item.i_category - all                             |                  55.02 |                  55.45 |
| statistics_tab about item.i_manufact_id - all                          |                  27.78 |                  40.78 |
| statistics_tab about item.i_manufact - all                             |                  63.51 |                  75.18 |
| statistics_tab about item.i_size - all                                 |                  42.85 |                  44.59 |
| statistics_tab about item.i_formulation - all                          |                  86.43 |                  88.85 |
| statistics_tab about item.i_color - all                                |                  46.35 |                  49.83 |
| statistics_tab about item.i_units - all                                |                  43.16 |                  41.48 |
| statistics_tab about item.i_container - all                            |                  37.70 |                  46.42 |
| statistics_tab about item.i_manager_id - all                           |                  24.00 |                  27.14 |
| statistics_tab about item.i_product_name - all                         |                 187.80 |                 228.27 |
| statistics_tab about promotion.p_promo_sk - all                        |                   6.75 |                   2.19 |
| statistics_tab about promotion.p_promo_id - all                        |                   1.76 |                   2.32 |
| statistics_tab about promotion.p_start_date_sk - all                   |                   1.46 |                   1.79 |
| statistics_tab about promotion.p_end_date_sk - all                     |                   1.35 |                   1.21 |
| statistics_tab about promotion.p_item_sk - all                         |                   1.36 |                   1.38 |
| statistics_tab about promotion.p_cost - all                            |                   1.19 |                   1.49 |
| statistics_tab about promotion.p_response_target - all                 |                   1.44 |                   1.63 |
| statistics_tab about promotion.p_promo_name - all                      |                   1.50 |                   1.55 |
| statistics_tab about promotion.p_channel_dmail - all                   |                   1.28 |                   1.43 |
| statistics_tab about promotion.p_channel_email - all                   |                   1.42 |                   1.24 |
| statistics_tab about promotion.p_channel_catalog - all                 |                   1.49 |                   1.31 |
| statistics_tab about promotion.p_channel_tv - all                      |                   1.30 |                   1.57 |
| statistics_tab about promotion.p_channel_radio - all                   |                   1.34 |                   1.40 |
| statistics_tab about promotion.p_channel_press - all                   |                   1.39 |                   1.02 |
| statistics_tab about promotion.p_channel_event - all                   |                   1.34 |                   1.15 |
| statistics_tab about promotion.p_channel_demo - all                    |                   1.68 |                   1.31 |
| statistics_tab about promotion.p_channel_details - all                 |                   1.92 |                   1.56 |
| statistics_tab about promotion.p_purpose - all                         |                   1.83 |                   0.89 |
| statistics_tab about promotion.p_discount_active - all                 |                   1.48 |                   1.26 |
| statistics_tab about reason.r_reason_sk - all                          |                   3.28 |                   1.11 |
| statistics_tab about reason.r_reason_id - all                          |                   1.06 |                   1.00 |
| statistics_tab about reason.r_reason_desc - all                        |                   1.25 |                   0.81 |
| statistics_tab about ship_mode.sm_ship_mode_sk - all                   |                   2.96 |                   1.11 |
| statistics_tab about ship_mode.sm_ship_mode_id - all                   |                   1.27 |                   1.01 |
| statistics_tab about ship_mode.sm_type - all                           |                   1.13 |                   1.01 |
| statistics_tab about ship_mode.sm_code - all                           |                   0.93 |                   0.90 |
| statistics_tab about ship_mode.sm_carrier - all                        |                   1.13 |                   0.84 |
| statistics_tab about ship_mode.sm_contract - all                       |                   0.99 |                   0.99 |
| statistics_tab about store.s_store_sk - all                            |                   3.84 |                   1.16 |
| statistics_tab about store.s_store_id - all                            |                   1.08 |                   1.17 |
| statistics_tab about store.s_rec_start_date - all                      |                   1.06 |                   1.99 |
| statistics_tab about store.s_rec_end_date - all                        |                   1.05 |                   1.66 |
| statistics_tab about store.s_closed_date_sk - all                      |                   0.93 |                   1.26 |
| statistics_tab about store.s_store_name - all                          |                   1.07 |                   1.58 |
| statistics_tab about store.s_number_employees - all                    |                   0.91 |                   1.18 |
| statistics_tab about store.s_floor_space - all                         |                   0.99 |                   1.13 |
| statistics_tab about store.s_hours - all                               |                   1.00 |                   1.00 |
| statistics_tab about store.s_manager - all                             |                   1.13 |                   1.21 |
| statistics_tab about store.s_market_id - all                           |                   0.90 |                   1.13 |
| statistics_tab about store.s_geography_class - all                     |                   1.08 |                   1.22 |
| statistics_tab about store.s_market_desc - all                         |                   1.08 |                   1.39 |
| statistics_tab about store.s_market_manager - all                      |                   1.22 |                   1.23 |
| statistics_tab about store.s_division_id - all                         |                   0.91 |                   1.34 |
| statistics_tab about store.s_division_name - all                       |                   1.25 |                   1.47 |
| statistics_tab about store.s_company_id - all                          |                   1.17 |                   1.49 |
| statistics_tab about store.s_company_name - all                        |                   1.08 |                   1.50 |
| statistics_tab about store.s_street_number - all                       |                   1.17 |                   1.45 |
| statistics_tab about store.s_street_name - all                         |                   1.14 |                   1.77 |
| statistics_tab about store.s_street_type - all                         |                   1.32 |                   1.23 |
| statistics_tab about store.s_suite_number - all                        |                   1.61 |                   1.67 |
| statistics_tab about store.s_city - all                                |                   1.14 |                   1.22 |
| statistics_tab about store.s_county - all                              |                   1.20 |                   1.22 |
| statistics_tab about store.s_state - all                               |                   0.78 |                   1.77 |
| statistics_tab about store.s_zip - all                                 |                   1.07 |                   1.60 |
| statistics_tab about store.s_country - all                             |                   1.03 |                   1.54 |
| statistics_tab about store.s_gmt_offset - all                          |                   0.89 |                   1.09 |
| statistics_tab about store.s_tax_precentage - all                      |                   0.74 |                   1.15 |
| statistics_tab about store_returns.sr_returned_date_sk - all           |               24299.54 |                1461.93 |
| statistics_tab about store_returns.sr_return_time_sk - all             |                 539.98 |                 524.38 |
| statistics_tab about store_returns.sr_item_sk - all                    |                1570.38 |                1834.17 |
| statistics_tab about store_returns.sr_customer_sk - all                |                1315.52 |                1305.09 |
| statistics_tab about store_returns.sr_cdemo_sk - all                   |                 622.79 |                 699.82 |
| statistics_tab about store_returns.sr_hdemo_sk - all                   |                 514.69 |                 509.86 |
| statistics_tab about store_returns.sr_addr_sk - all                    |                 586.53 |                 605.62 |
| statistics_tab about store_returns.sr_store_sk - all                   |                1265.67 |                1552.75 |
| statistics_tab about store_returns.sr_reason_sk - all                  |                 496.78 |                 539.66 |
| statistics_tab about store_returns.sr_ticket_number - all              |                 803.52 |                 589.50 |
| statistics_tab about store_returns.sr_return_quantity - all            |                 530.03 |                 582.95 |
| statistics_tab about store_returns.sr_return_amt - all                 |                 933.39 |                 942.11 |
| statistics_tab about store_returns.sr_return_tax - all                 |                 848.01 |                 824.98 |
| statistics_tab about store_returns.sr_return_amt_inc_tax - all         |                 948.49 |                1064.15 |
| statistics_tab about store_returns.sr_fee - all                        |                 865.77 |                 897.53 |
| statistics_tab about store_returns.sr_return_ship_cost - all           |                1030.25 |                 903.54 |
| statistics_tab about store_returns.sr_refunded_cash - all              |                 925.69 |                 918.44 |
| statistics_tab about store_returns.sr_reversed_charge - all            |                 881.71 |                1132.54 |
| statistics_tab about store_returns.sr_store_credit - all               |                 880.73 |                 990.66 |
| statistics_tab about store_returns.sr_net_loss - all                   |                 964.03 |                 956.21 |
| statistics_tab about store_sales.ss_sold_date_sk - all                 |              207108.63 |                8015.79 |
| statistics_tab about store_sales.ss_sold_time_sk - all                 |                4433.67 |                4930.68 |
| statistics_tab about store_sales.ss_item_sk - all                      |               20719.93 |               19704.62 |
| statistics_tab about store_sales.ss_customer_sk - all                  |                7592.92 |                7897.70 |
| statistics_tab about store_sales.ss_cdemo_sk - all                     |                4921.20 |                5315.71 |
| statistics_tab about store_sales.ss_hdemo_sk - all                     |                5002.15 |                4882.80 |
| statistics_tab about store_sales.ss_addr_sk - all                      |                4764.58 |                4981.03 |
| statistics_tab about store_sales.ss_store_sk - all                     |                7781.49 |                7756.24 |
| statistics_tab about store_sales.ss_promo_sk - all                     |               18988.25 |               18952.47 |
| statistics_tab about store_sales.ss_ticket_number - all                |                4949.18 |                5285.99 |
| statistics_tab about store_sales.ss_quantity - all                     |                4589.99 |                4980.38 |
| statistics_tab about store_sales.ss_wholesale_cost - all               |                8876.35 |                8778.17 |
| statistics_tab about store_sales.ss_list_price - all                   |                8689.16 |                9228.09 |
| statistics_tab about store_sales.ss_sales_price - all                  |                9536.63 |                9454.70 |
| statistics_tab about store_sales.ss_ext_discount_amt - all             |                7437.10 |                7460.23 |
| statistics_tab about store_sales.ss_ext_sales_price - all              |                9223.05 |                9759.16 |
| statistics_tab about store_sales.ss_ext_wholesale_cost - all           |                9497.19 |               10044.52 |
| statistics_tab about store_sales.ss_ext_list_price - all               |                9988.06 |               10541.28 |
| statistics_tab about store_sales.ss_ext_tax - all                      |                8665.31 |                9178.94 |
| statistics_tab about store_sales.ss_coupon_amt - all                   |                7693.21 |                7624.52 |
| statistics_tab about store_sales.ss_net_paid - all                     |                9427.76 |               10681.08 |
| statistics_tab about store_sales.ss_net_paid_inc_tax - all             |                9679.07 |               10448.44 |
| statistics_tab about store_sales.ss_net_profit - all                   |                9714.16 |               10068.37 |
| statistics_tab about time_dim.t_time_sk - all                          |                  81.14 |                  20.26 |
| statistics_tab about time_dim.t_time_id - all                          |                  87.87 |                  91.44 |
| statistics_tab about time_dim.t_time - all                             |                  13.95 |                  12.72 |
| statistics_tab about time_dim.t_hour - all                             |                  13.17 |                  11.99 |
| statistics_tab about time_dim.t_minute - all                           |                  17.78 |                  12.64 |
| statistics_tab about time_dim.t_second - all                           |                  14.74 |                  14.14 |
| statistics_tab about time_dim.t_am_pm - all                            |                  32.09 |                  31.36 |
| statistics_tab about time_dim.t_shift - all                            |                  30.39 |                  28.67 |
| statistics_tab about time_dim.t_sub_shift - all                        |                  33.24 |                  29.97 |
| statistics_tab about time_dim.t_meal_time - all                        |                  27.14 |                  26.33 |
| statistics_tab about warehouse.w_warehouse_sk - all                    |                   4.02 |                   1.31 |
| statistics_tab about warehouse.w_warehouse_id - all                    |                   1.31 |                   1.07 |
| statistics_tab about warehouse.w_warehouse_name - all                  |                   1.58 |                   1.01 |
| statistics_tab about warehouse.w_warehouse_sq_ft - all                 |                   1.54 |                   0.93 |
| statistics_tab about warehouse.w_street_number - all                   |                   1.52 |                   1.14 |
| statistics_tab about warehouse.w_street_name - all                     |                   1.57 |                   1.24 |
| statistics_tab about warehouse.w_street_type - all                     |                   1.64 |                   1.01 |
| statistics_tab about warehouse.w_suite_number - all                    |                   1.68 |                   0.85 |
| statistics_tab about warehouse.w_city - all                            |                   1.47 |                   0.97 |
| statistics_tab about warehouse.w_county - all                          |                   1.73 |                   1.00 |
| statistics_tab about warehouse.w_state - all                           |                   1.53 |                   1.05 |
| statistics_tab about warehouse.w_zip - all                             |                   1.43 |                   0.93 |
| statistics_tab about warehouse.w_country - all                         |                   1.68 |                   1.19 |
| statistics_tab about warehouse.w_gmt_offset - all                      |                   1.56 |                   0.99 |
| statistics_tab about web_page.wp_web_page_sk - all                     |                   4.55 |                   0.87 |
| statistics_tab about web_page.wp_web_page_id - all                     |                   1.64 |                   1.12 |
| statistics_tab about web_page.wp_rec_start_date - all                  |                   1.68 |                   0.95 |
| statistics_tab about web_page.wp_rec_end_date - all                    |                   2.01 |                   1.13 |
| statistics_tab about web_page.wp_creation_date_sk - all                |                   1.60 |                   0.95 |
| statistics_tab about web_page.wp_access_date_sk - all                  |                   1.58 |                   0.93 |
| statistics_tab about web_page.wp_autogen_flag - all                    |                   1.76 |                   1.14 |
| statistics_tab about web_page.wp_customer_sk - all                     |                   1.56 |                   1.21 |
| statistics_tab about web_page.wp_url - all                             |                   1.72 |                   3.10 |
| statistics_tab about web_page.wp_type - all                            |                   1.83 |                   1.42 |
| statistics_tab about web_page.wp_char_count - all                      |                   1.57 |                   1.01 |
| statistics_tab about web_page.wp_link_count - all                      |                   1.87 |                   0.83 |
| statistics_tab about web_page.wp_image_count - all                     |                   1.95 |                   0.89 |
| statistics_tab about web_page.wp_max_ad_count - all                    |                   1.54 |                   1.00 |
| statistics_tab about web_returns.wr_returned_date_sk - all             |                5805.10 |                 352.52 |
| statistics_tab about web_returns.wr_returned_time_sk - all             |                 175.69 |                 159.86 |
| statistics_tab about web_returns.wr_item_sk - all                      |                 360.27 |                 333.59 |
| statistics_tab about web_returns.wr_refunded_customer_sk - all         |                 177.43 |                 169.66 |
| statistics_tab about web_returns.wr_refunded_cdemo_sk - all            |                 176.62 |                 176.75 |
| statistics_tab about web_returns.wr_refunded_hdemo_sk - all            |                 150.26 |                 146.91 |
| statistics_tab about web_returns.wr_refunded_addr_sk - all             |                 171.76 |                 172.89 |
| statistics_tab about web_returns.wr_returning_customer_sk - all        |                 388.64 |                 345.14 |
| statistics_tab about web_returns.wr_returning_cdemo_sk - all           |                 179.03 |                 174.78 |
| statistics_tab about web_returns.wr_returning_hdemo_sk - all           |                 151.82 |                 149.36 |
| statistics_tab about web_returns.wr_returning_addr_sk - all            |                 166.30 |                 339.27 |
| statistics_tab about web_returns.wr_web_page_sk - all                  |                 136.41 |                 184.26 |
| statistics_tab about web_returns.wr_reason_sk - all                    |                 136.40 |                 137.32 |
| statistics_tab about web_returns.wr_order_number - all                 |                 218.74 |                 153.52 |
| statistics_tab about web_returns.wr_return_quantity - all              |                 141.56 |                 178.47 |
| statistics_tab about web_returns.wr_return_amt - all                   |                 258.67 |                 262.44 |
| statistics_tab about web_returns.wr_return_tax - all                   |                 229.79 |                 238.57 |
| statistics_tab about web_returns.wr_return_amt_inc_tax - all           |                 255.91 |                 260.30 |
| statistics_tab about web_returns.wr_fee - all                          |                 236.44 |                 245.26 |
| statistics_tab about web_returns.wr_return_ship_cost - all             |                 265.58 |                 261.28 |
| statistics_tab about web_returns.wr_refunded_cash - all                |                 263.98 |                 310.50 |
| statistics_tab about web_returns.wr_reversed_charge - all              |                 246.38 |                 291.80 |
| statistics_tab about web_returns.wr_account_credit - all               |                 310.38 |                 276.54 |
| statistics_tab about web_returns.wr_net_loss - all                     |                 315.55 |                 267.02 |
| statistics_tab about web_sales.ws_sold_date_sk - all                   |               65312.09 |                2127.99 |
| statistics_tab about web_sales.ws_sold_time_sk - all                   |                1214.88 |                1251.13 |
| statistics_tab about web_sales.ws_ship_date_sk - all                   |                4018.88 |                3937.45 |
| statistics_tab about web_sales.ws_item_sk - all                        |                4490.02 |                4381.35 |
| statistics_tab about web_sales.ws_bill_customer_sk - all               |                1811.46 |                1959.55 |
| statistics_tab about web_sales.ws_bill_cdemo_sk - all                  |                1355.61 |                1299.15 |
| statistics_tab about web_sales.ws_bill_hdemo_sk - all                  |                1214.45 |                1166.05 |
| statistics_tab about web_sales.ws_bill_addr_sk - all                   |                1325.82 |                1569.55 |
| statistics_tab about web_sales.ws_ship_customer_sk - all               |                1971.45 |                2027.68 |
| statistics_tab about web_sales.ws_ship_cdemo_sk - all                  |                1529.45 |                1346.46 |
| statistics_tab about web_sales.ws_ship_hdemo_sk - all                  |                1217.30 |                1160.70 |
| statistics_tab about web_sales.ws_ship_addr_sk - all                   |                1914.15 |                1911.12 |
| statistics_tab about web_sales.ws_web_page_sk - all                    |                1347.41 |                1363.05 |
| statistics_tab about web_sales.ws_web_site_sk - all                    |                3607.82 |                3665.59 |
| statistics_tab about web_sales.ws_ship_mode_sk - all                   |                1227.96 |                1259.78 |
| statistics_tab about web_sales.ws_warehouse_sk - all                   |                3047.79 |                2842.91 |
| statistics_tab about web_sales.ws_promo_sk - all                       |                4304.47 |                4721.25 |
| statistics_tab about web_sales.ws_order_number - all                   |                1491.90 |                1708.50 |
| statistics_tab about web_sales.ws_quantity - all                       |                1447.17 |                1489.46 |
| statistics_tab about web_sales.ws_wholesale_cost - all                 |                2214.63 |                2363.81 |
| statistics_tab about web_sales.ws_list_price - all                     |                2441.25 |                2400.95 |
| statistics_tab about web_sales.ws_sales_price - all                    |                2218.71 |                2411.76 |
| statistics_tab about web_sales.ws_ext_discount_amt - all               |                2510.62 |                2614.46 |
| statistics_tab about web_sales.ws_ext_sales_price - all                |                2566.21 |                2554.16 |
| statistics_tab about web_sales.ws_ext_wholesale_cost - all             |                2446.42 |                2451.59 |
| statistics_tab about web_sales.ws_ext_list_price - all                 |                2788.67 |                3352.23 |
| statistics_tab about web_sales.ws_ext_tax - all                        |                2230.43 |                2416.14 |
| statistics_tab about web_sales.ws_coupon_amt - all                     |                2063.00 |                2051.56 |
| statistics_tab about web_sales.ws_ext_ship_cost - all                  |                2398.18 |                2590.85 |
| statistics_tab about web_sales.ws_net_paid - all                       |                2493.43 |                2675.84 |
| statistics_tab about web_sales.ws_net_paid_inc_tax - all               |                2649.27 |                2578.46 |
| statistics_tab about web_sales.ws_net_paid_inc_ship - all              |                2670.40 |                2695.22 |
| statistics_tab about web_sales.ws_net_paid_inc_ship_tax - all          |                2702.72 |                2987.79 |
| statistics_tab about web_sales.ws_net_profit - all                     |                2597.53 |                2688.62 |
| statistics_tab about web_site.web_site_sk - all                        |                   5.85 |                   1.47 |
| statistics_tab about web_site.web_site_id - all                        |                   1.53 |                   1.18 |
| statistics_tab about web_site.web_rec_start_date - all                 |                   1.58 |                   0.88 |
| statistics_tab about web_site.web_rec_end_date - all                   |                   1.24 |                   0.79 |
| statistics_tab about web_site.web_name - all                           |                   1.47 |                   0.78 |
| statistics_tab about web_site.web_open_date_sk - all                   |                   1.12 |                   0.66 |
| statistics_tab about web_site.web_close_date_sk - all                  |                   1.28 |                   0.75 |
| statistics_tab about web_site.web_class - all                          |                   1.11 |                   1.21 |
| statistics_tab about web_site.web_manager - all                        |                   1.29 |                   1.01 |
| statistics_tab about web_site.web_mkt_id - all                         |                   1.10 |                   0.81 |
| statistics_tab about web_site.web_mkt_class - all                      |                   1.60 |                   0.94 |
| statistics_tab about web_site.web_mkt_desc - all                       |                   1.65 |                   0.96 |
| statistics_tab about web_site.web_market_manager - all                 |                   1.43 |                   0.90 |
| statistics_tab about web_site.web_company_id - all                     |                   1.51 |                   0.61 |
| statistics_tab about web_site.web_company_name - all                   |                   1.40 |                   0.63 |
| statistics_tab about web_site.web_street_number - all                  |                   1.43 |                   0.58 |
| statistics_tab about web_site.web_street_name - all                    |                   1.47 |                   1.15 |
| statistics_tab about web_site.web_street_type - all                    |                   1.40 |                   0.93 |
| statistics_tab about web_site.web_suite_number - all                   |                   1.40 |                   0.94 |
| statistics_tab about web_site.web_city - all                           |                   1.51 |                   1.11 |
| statistics_tab about web_site.web_county - all                         |                   1.42 |                   0.95 |
| statistics_tab about web_site.web_state - all                          |                   1.27 |                   1.03 |
| statistics_tab about web_site.web_zip - all                            |                   1.36 |                   0.80 |
| statistics_tab about web_site.web_country - all                        |                   1.22 |                   0.64 |
| statistics_tab about web_site.web_gmt_offset - all                     |                   1.45 |                   0.82 |
| statistics_tab about web_site.web_tax_percentage - all                 |                   1.60 |                   0.78 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Benchmarking phase: SUT deployment

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| postgresql-1-1-1-1 |       898.90 |      1.94 |          20.93 |                 41.18 |
| postgresql-1-1-2-1 |       866.56 |      1.90 |          23.70 |                 43.96 |

### Missing Monitoring Metrics
* CPU Throttling Rate [s/s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-2-1 (bexhoma-metrics-postgresql-1-1-2-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-2-1 (bexhoma-metrics-postgresql-1-1-2-1-benchmarking.log, expected: series exists only while non-zero)

### Tests
* TEST skipped: Loading measured in this experiment (storage reused, loading times inherited: PostgreSQL-1)
* TEST skipped: Data parameters as requested (unknown, assumed: PostgreSQL-1 index_method)
* TEST passed: Init scripts without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (58 metric files)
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













## MonetDB at SF 30

An example of MonetDB at SF=30, power and throughput test, is on [Example: Benchmark MonetDB](Example-MonetDB.md#tpc-ds-at-sf-30).
