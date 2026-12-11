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
BEXHOMA_NODE_SUT="cl-worker11"
BEXHOMA_NODE_LOAD="cl-worker19"
BEXHOMA_NODE_BENCHMARK="cl-worker19"
LOG_DIR="./logs_tests"
BEXHOMA_MS=1
BEXHOMA_STORAGE_CLASS="shared"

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
* Duration: 617s 
* Code: 1796839948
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
  * disk:1110345
  * datadisk:5788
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
    * code:1796839948

### Ingestion
* PostgreSQL-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1796839948-5bcb57c545-njhw2: 0

### Workflow

#### Actual

* DBMS PostgreSQL-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS PostgreSQL-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| PostgreSQL-1-1 |                1 |    1 |       93.00 |           3.00 |            1.00 |         43.00 |           36.00 |              8 |         0 |             | None           |             0 | False         |               38.71 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        190 |            0.37 |             9901.63 |           1875.79 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        190 |            0.37 |             9901.63 |           1875.79 |          -1 |

#### Query Completion per Phase

| phase            |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:-----------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| postgresql-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   postgresql-1-1-1-1-1 |
|:--------------|-----------------------:|
| TPC-DS Q1     |                 119.57 |
| TPC-DS Q2     |                 484.81 |
| TPC-DS Q3     |                 110.92 |
| TPC-DS Q4     |                5809.37 |
| TPC-DS Q5     |                 465.67 |
| TPC-DS Q6     |               62878.27 |
| TPC-DS Q7     |                 395.57 |
| TPC-DS Q8     |                  59.39 |
| TPC-DS Q9     |                2237.48 |
| TPC-DS Q10    |                1200.18 |
| TPC-DS Q11    |                4065.40 |
| TPC-DS Q12    |                  64.57 |
| TPC-DS Q13    |                 621.03 |
| TPC-DS Q14a+b |                2823.85 |
| TPC-DS Q15    |                 113.85 |
| TPC-DS Q16    |                 291.22 |
| TPC-DS Q17    |                 326.31 |
| TPC-DS Q18    |                 394.86 |
| TPC-DS Q19    |                 146.71 |
| TPC-DS Q20    |                  94.57 |
| TPC-DS Q21    |                 300.76 |
| TPC-DS Q22    |                3035.06 |
| TPC-DS Q23a+b |                4017.94 |
| TPC-DS Q24a+b |                 566.54 |
| TPC-DS Q25    |                 264.01 |
| TPC-DS Q26    |                 250.66 |
| TPC-DS Q27    |                 376.66 |
| TPC-DS Q28    |                1393.57 |
| TPC-DS Q29    |                 275.47 |
| TPC-DS Q30    |                8077.87 |
| TPC-DS Q31    |                1387.30 |
| TPC-DS Q32    |                 177.60 |
| TPC-DS Q33    |                 391.28 |
| TPC-DS Q34    |                  25.24 |
| TPC-DS Q35    |                 960.01 |
| TPC-DS Q36    |                 268.99 |
| TPC-DS Q37    |                 357.49 |
| TPC-DS Q38    |                1084.67 |
| TPC-DS Q39a+b |                2322.54 |
| TPC-DS Q40    |                 106.71 |
| TPC-DS Q41    |                 693.87 |
| TPC-DS Q42    |                  93.98 |
| TPC-DS Q43    |                  29.63 |
| TPC-DS Q44    |                 382.98 |
| TPC-DS Q45    |                  77.72 |
| TPC-DS Q46    |                  26.99 |
| TPC-DS Q47    |                1353.87 |
| TPC-DS Q48    |                 567.21 |
| TPC-DS Q49    |                 671.12 |
| TPC-DS Q50    |                 434.84 |
| TPC-DS Q51    |                 766.44 |
| TPC-DS Q52    |                  97.37 |
| TPC-DS Q53    |                 117.10 |
| TPC-DS Q54    |                  67.58 |
| TPC-DS Q55    |                  91.86 |
| TPC-DS Q56    |                 401.60 |
| TPC-DS Q57    |                 872.58 |
| TPC-DS Q58    |                 367.75 |
| TPC-DS Q59    |                 618.72 |
| TPC-DS Q60    |                 363.57 |
| TPC-DS Q61    |                 110.21 |
| TPC-DS Q62    |                 115.50 |
| TPC-DS Q63    |                 133.04 |
| TPC-DS Q64    |                 669.22 |
| TPC-DS Q65    |                 540.98 |
| TPC-DS Q66    |                 177.75 |
| TPC-DS Q67    |                2675.79 |
| TPC-DS Q68    |                  45.44 |
| TPC-DS Q69    |                 426.13 |
| TPC-DS Q70    |                 422.67 |
| TPC-DS Q71    |                 270.94 |
| TPC-DS Q72    |                 870.49 |
| TPC-DS Q73    |                  92.00 |
| TPC-DS Q74    |                 937.91 |
| TPC-DS Q75    |                 774.49 |
| TPC-DS Q76    |                 137.78 |
| TPC-DS Q77    |                 282.91 |
| TPC-DS Q78    |                1433.82 |
| TPC-DS Q79    |                 146.12 |
| TPC-DS Q80    |                 370.48 |
| TPC-DS Q81    |               35835.66 |
| TPC-DS Q82    |                 350.69 |
| TPC-DS Q83    |                  70.90 |
| TPC-DS Q84    |                  21.31 |
| TPC-DS Q85    |                 282.44 |
| TPC-DS Q86    |                 176.25 |
| TPC-DS Q87    |                 929.55 |
| TPC-DS Q88    |                2080.59 |
| TPC-DS Q89    |                 149.21 |
| TPC-DS Q90    |                 101.64 |
| TPC-DS Q91    |                 125.14 |
| TPC-DS Q92    |                  74.68 |
| TPC-DS Q93    |                 249.18 |
| TPC-DS Q94    |                 130.71 |
| TPC-DS Q95    |                2899.79 |
| TPC-DS Q96    |                  96.14 |
| TPC-DS Q97    |                 425.18 |
| TPC-DS Q98    |                 148.67 |
| TPC-DS Q99    |                 186.49 |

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
Moreover the loading times (schema creation, ingestion and indexing), the geometric mean of query execution times and the TPC-DS metrics power and throughput are reported.
The results are not official TPC-DS results.
The data maintenance functions are not included.

To see the summary again you can simply call `bexhoma summary -e 1750150367` with the experiment code.

For a more detailed query-wise evaluation you can call `dbmsbenchmarker read -r ~/benchmarks/1750150367 -e yes`.

To inspect result sets you can call `python evaluate.py -r ~/benchmarks/ -e 1750150367 -q 4 resultsets` (here: for query 4).

To compare result sets you can call `dbmsinspect -r ~/benchmarks -c 1750150367 -q 4` (here: for query 4).
This shows the differences in result sets only.


### Detailed Evaluation

Results are transformed into pandas DataFrames and can be inspected in more detail.
Detailed evaluations can be done using DBMSBenchmarker
* [Dashboard](https://dbmsbenchmarker.readthedocs.io/en/latest/Dashboard.html)
* [Jupyter Notebooks](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/evaluator_dbmsbenchmarker/notebooks/)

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
                [-et EXPERIMENT_TIMEOUT] [-lt LOADING_TIMEOUT]
                [-lit LOADING_IDLE_TIMEOUT] [-nc NUM_CONFIG]
                [-ne NUM_QUERY_EXECUTORS] [-nw NUM_WORKER]
                [-nwr NUM_WORKER_REPLICAS] [-nws NUM_WORKER_SHARDS]
                [-xddl DDL_PARAMETERS] [-nlp NUM_LOADING_PODS]
                [-nlt NUM_LOADING_THREADS] [-sf SCALING_FACTOR] [-t TIMEOUT]
                [-lr LIMIT_RAM] [-lc LIMIT_CPU] [-rr REQUEST_RAM]
                [-rc REQUEST_CPU] [-rct REQUEST_CPU_TYPE] [-rg REQUEST_GPU]
                [-rgt REQUEST_GPU_TYPE] [-rst REQUEST_STORAGE_TYPE]
                [-rss REQUEST_STORAGE_SIZE] [-rsr] [-rsrp]
                [-rnn [REQUEST_NODE_NAME]] [-rnl [REQUEST_NODE_LOADING]]
                [-rnb [REQUEST_NODE_BENCHMARKING]]
                [-rnp [REQUEST_NODE_POOLING]] [-rnw [REQUEST_NODE_WORKER]]
                [-mtn MULTI_TENANT_NUM] [-mtb MULTI_TENANT_BY] [-mtv] [-rp]
                [--set SETS]
                [-dbms [{PostgreSQL,MySQL,MariaDB,MariaDBCS,MonetDB,ClickHouse,ClickHouseCluster,ClickHouseKeeper,StarRocks,StarRocksCluster,DB2} ...]]
                [-xlit LIMIT_IMPORT_TABLE] [-xdt] [-xqr NUM_RUN]
                [-xnls NUM_LOADING_SPLIT] [-xii] [-xic] [-xis] [-xcol] [-xrcp]
                [-xrd] [-xshq] [-xaq ACTIVE_QUERIES] [-xve] [-xse]
                [-xrw RECONNECT_WAIT]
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
  -sf SCALING_FACTOR, --scaling-factor SCALING_FACTOR
                        scaling factor controlling dataset size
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
  -dbms [{PostgreSQL,MySQL,MariaDB,MariaDBCS,MonetDB,ClickHouse,ClickHouseCluster,ClickHouseKeeper,StarRocks,StarRocksCluster,DB2} ...], --dbms [{PostgreSQL,MySQL,MariaDB,MariaDBCS,MonetDB,ClickHouse,ClickHouseCluster,ClickHouseKeeper,StarRocks,StarRocksCluster,DB2} ...]
                        one or more DBMS engines to test
  -xlit LIMIT_IMPORT_TABLE, --xlimit-import-table LIMIT_IMPORT_TABLE
                        import only this table (useful for partial re-loads)
  -xdt, --xdata-transfer
                        also measure data transfer volume per query
  -xqr NUM_RUN, --xnum-query-runs NUM_RUN
                        number of times to repeat each query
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
* Duration: 1346s 
* Code: 1796840628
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
  * disk:1109572
  * datadisk:14228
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
    * code:1796840628

### Ingestion
* PostgreSQL-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1796840628-6fd6b5d64d-2x896: 0

### Workflow

#### Actual

* DBMS PostgreSQL-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS PostgreSQL-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| PostgreSQL-1-1 |                1 |    3 |      211.00 |           4.00 |            1.00 |        120.00 |           78.00 |              8 |         0 |             | None           |             0 | False         |               51.18 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               99 |                  99 |        819 |            0.91 |            12072.50 |           1305.49 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               99 |                  99 |        819 |            0.91 |            12072.50 |           1305.49 |          -1 |

#### Query Completion per Phase

| phase            |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:-----------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| postgresql-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   postgresql-1-1-1-1-1 |
|:--------------|-----------------------:|
| TPC-DS Q1     |                 224.67 |
| TPC-DS Q2     |                 879.32 |
| TPC-DS Q3     |                 491.22 |
| TPC-DS Q4     |               17926.18 |
| TPC-DS Q5     |                1954.73 |
| TPC-DS Q6     |              221828.32 |
| TPC-DS Q7     |                 625.88 |
| TPC-DS Q8     |                 119.83 |
| TPC-DS Q9     |                3936.25 |
| TPC-DS Q10    |                1400.96 |
| TPC-DS Q11    |               12315.45 |
| TPC-DS Q12    |                 151.10 |
| TPC-DS Q13    |                1342.56 |
| TPC-DS Q14a+b |                9825.90 |
| TPC-DS Q15    |                 332.61 |
| TPC-DS Q16    |                 515.28 |
| TPC-DS Q17    |                 815.85 |
| TPC-DS Q18    |                 776.27 |
| TPC-DS Q19    |                 596.62 |
| TPC-DS Q20    |                 291.49 |
| TPC-DS Q21    |                 641.55 |
| TPC-DS Q22    |                7669.43 |
| TPC-DS Q23a+b |               13106.94 |
| TPC-DS Q24a+b |                1348.77 |
| TPC-DS Q25    |                 947.57 |
| TPC-DS Q26    |                 472.15 |
| TPC-DS Q27    |                 711.65 |
| TPC-DS Q28    |                2946.61 |
| TPC-DS Q29    |                 862.87 |
| TPC-DS Q30    |               79461.21 |
| TPC-DS Q31    |                4171.87 |
| TPC-DS Q32    |                 305.36 |
| TPC-DS Q33    |                 909.04 |
| TPC-DS Q34    |                  52.43 |
| TPC-DS Q35    |                1772.08 |
| TPC-DS Q36    |                 935.68 |
| TPC-DS Q37    |                 904.41 |
| TPC-DS Q38    |                3621.70 |
| TPC-DS Q39a+b |                6154.00 |
| TPC-DS Q40    |                 302.24 |
| TPC-DS Q41    |                2937.87 |
| TPC-DS Q42    |                 324.65 |
| TPC-DS Q43    |                  63.98 |
| TPC-DS Q44    |                   2.29 |
| TPC-DS Q45    |                 211.72 |
| TPC-DS Q46    |                  68.26 |
| TPC-DS Q47    |                4443.69 |
| TPC-DS Q48    |                1338.64 |
| TPC-DS Q49    |                1311.81 |
| TPC-DS Q50    |                1653.32 |
| TPC-DS Q51    |                2952.39 |
| TPC-DS Q52    |                 312.59 |
| TPC-DS Q53    |                 387.35 |
| TPC-DS Q54    |                  74.50 |
| TPC-DS Q55    |                 496.39 |
| TPC-DS Q56    |                 884.48 |
| TPC-DS Q57    |                2244.87 |
| TPC-DS Q58    |                 848.49 |
| TPC-DS Q59    |                1485.68 |
| TPC-DS Q60    |                 807.82 |
| TPC-DS Q61    |                 140.51 |
| TPC-DS Q62    |                 303.38 |
| TPC-DS Q63    |                 390.99 |
| TPC-DS Q64    |                1378.90 |
| TPC-DS Q65    |                1879.48 |
| TPC-DS Q66    |                 655.83 |
| TPC-DS Q67    |               10320.91 |
| TPC-DS Q68    |                  81.53 |
| TPC-DS Q69    |                 814.71 |
| TPC-DS Q70    |                1179.22 |
| TPC-DS Q71    |                 819.12 |
| TPC-DS Q72    |                2777.82 |
| TPC-DS Q73    |                  39.08 |
| TPC-DS Q74    |                2091.01 |
| TPC-DS Q75    |                3138.28 |
| TPC-DS Q76    |                 447.98 |
| TPC-DS Q77    |                 680.19 |
| TPC-DS Q78    |                5813.58 |
| TPC-DS Q79    |                 472.10 |
| TPC-DS Q80    |                 890.64 |
| TPC-DS Q81    |              326475.47 |
| TPC-DS Q82    |                1547.33 |
| TPC-DS Q83    |                 145.88 |
| TPC-DS Q84    |                  30.56 |
| TPC-DS Q85    |                 447.05 |
| TPC-DS Q86    |                 557.99 |
| TPC-DS Q87    |                2737.73 |
| TPC-DS Q88    |                3379.96 |
| TPC-DS Q89    |                 524.05 |
| TPC-DS Q90    |                 308.04 |
| TPC-DS Q91    |                 164.61 |
| TPC-DS Q92    |                 151.03 |
| TPC-DS Q93    |                 951.72 |
| TPC-DS Q94    |                 369.92 |
| TPC-DS Q95    |                7439.67 |
| TPC-DS Q96    |                 294.81 |
| TPC-DS Q97    |                1074.95 |
| TPC-DS Q98    |                 449.24 |
| TPC-DS Q99    |                 608.57 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| postgresql-1-1-1-1 |       266.88 |      2.89 |           6.37 |                 13.05 |

### Benchmarking phase: SUT deployment

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| postgresql-1-1-1-1 |       935.78 |      2.00 |           8.22 |                 15.32 |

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
* Duration: 853s 
* Code: 1796842039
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
  * disk:1114450
  * datadisk:5792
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
    * code:1796842039
* postgresql-1-1-2-1-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1125815
  * datadisk:5792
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
    * code:1796842039
* postgresql-1-1-2-1-2 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1125815
  * datadisk:5792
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
    * code:1796842039

### Ingestion
* PostgreSQL-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1796842039-6768bc484f-fnvdb: 0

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
| PostgreSQL-1-1 |                1 |    1 |      100.00 |           3.00 |            1.00 |         45.00 |           41.00 |              8 |         0 |             | None           |             0 | False         |               36.00 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        180 |            0.39 |             9470.53 |           1980.00 |          -1 |
| postgresql-1-1-2-1-1 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       1 | 1.00 |               99 |                  99 |        201 |            0.39 |             9348.09 |           1773.13 |          -1 |
| postgresql-1-1-2-1-2 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       2 | 1.00 |               99 |                  99 |        181 |            0.40 |             9229.31 |           1969.06 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        180 |            0.39 |             9470.53 |           1980.00 |          -1 |
| postgresql-1-1-2 | postgresql-1-1-2 |                1 |        2 |               1 |           2 | 1.00 |              198 |                 198 |        201 |            0.40 |             9288.51 |           3546.27 |          -1 |

#### Query Completion per Phase

| phase            |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:-----------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| postgresql-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |
| postgresql-1-1-2 |      2 | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   postgresql-1-1-1-1-1 |   postgresql-1-1-2-1-1 |   postgresql-1-1-2-1-2 |
|:--------------|-----------------------:|-----------------------:|-----------------------:|
| TPC-DS Q1     |                 102.01 |                 111.47 |                 108.73 |
| TPC-DS Q2     |                 392.90 |                 405.90 |                 427.12 |
| TPC-DS Q3     |                 114.85 |                 122.52 |                 120.86 |
| TPC-DS Q4     |                6531.09 |                6596.67 |                6439.73 |
| TPC-DS Q5     |                 539.05 |                 551.57 |                 810.36 |
| TPC-DS Q6     |               56163.45 |               56679.63 |               56028.21 |
| TPC-DS Q7     |                 373.83 |                 384.09 |                 350.47 |
| TPC-DS Q8     |                  61.44 |                  61.14 |                  60.23 |
| TPC-DS Q9     |                2161.48 |                2159.32 |                2161.52 |
| TPC-DS Q10    |                1156.88 |                1067.09 |                1085.89 |
| TPC-DS Q11    |                3668.61 |                3945.57 |                3752.17 |
| TPC-DS Q12    |                  61.35 |                  63.56 |                  60.37 |
| TPC-DS Q13    |                 546.01 |                 569.18 |                 569.80 |
| TPC-DS Q14a+b |                2501.00 |                3449.63 |                2928.52 |
| TPC-DS Q15    |                 114.61 |                 108.91 |                 114.75 |
| TPC-DS Q16    |                 223.75 |                 219.14 |                 216.87 |
| TPC-DS Q17    |                 291.32 |                 292.51 |                 289.42 |
| TPC-DS Q18    |                 417.97 |                 378.56 |                 389.94 |
| TPC-DS Q19    |                 143.17 |                 142.55 |                 143.04 |
| TPC-DS Q20    |                  92.02 |                  90.78 |                  93.25 |
| TPC-DS Q21    |                 269.66 |                 264.24 |                 269.35 |
| TPC-DS Q22    |                3143.82 |                3177.12 |                3142.81 |
| TPC-DS Q23a+b |                3905.11 |                4392.99 |                3705.29 |
| TPC-DS Q24a+b |                 581.29 |                 819.25 |                 526.72 |
| TPC-DS Q25    |                 288.03 |                 306.83 |                 290.72 |
| TPC-DS Q26    |                 250.30 |                 229.44 |                 246.53 |
| TPC-DS Q27    |                 353.38 |                 356.80 |                 377.71 |
| TPC-DS Q28    |                1575.41 |                1701.55 |                1766.78 |
| TPC-DS Q29    |                 314.89 |                 353.68 |                 326.52 |
| TPC-DS Q30    |                8779.31 |               10091.26 |                8935.13 |
| TPC-DS Q31    |                1513.30 |                1704.99 |                1585.73 |
| TPC-DS Q32    |                 147.68 |                 153.61 |                 152.09 |
| TPC-DS Q33    |                 346.97 |                 443.94 |                 357.01 |
| TPC-DS Q34    |                  25.03 |                  28.22 |                  24.02 |
| TPC-DS Q35    |                1430.20 |                1282.32 |                1236.82 |
| TPC-DS Q36    |                 305.98 |                 352.13 |                 337.43 |
| TPC-DS Q37    |                 380.47 |                 409.24 |                 399.22 |
| TPC-DS Q38    |                 978.74 |                1044.65 |                1234.31 |
| TPC-DS Q39a+b |                2417.16 |                2781.58 |                2518.93 |
| TPC-DS Q40    |                 116.67 |                 114.53 |                 117.70 |
| TPC-DS Q41    |                 838.94 |                 908.65 |                 853.00 |
| TPC-DS Q42    |                 105.85 |                 110.68 |                 108.24 |
| TPC-DS Q43    |                  25.58 |                  21.34 |                  22.54 |
| TPC-DS Q44    |                 466.84 |                 495.07 |                 464.21 |
| TPC-DS Q45    |                  76.78 |                  82.33 |                  82.79 |
| TPC-DS Q46    |                  31.50 |                  31.20 |                  29.42 |
| TPC-DS Q47    |                1550.36 |                1747.54 |                1616.19 |
| TPC-DS Q48    |                 589.66 |                 611.18 |                 587.72 |
| TPC-DS Q49    |                 534.09 |                 584.44 |                 799.78 |
| TPC-DS Q50    |                 436.02 |                 388.24 |                 392.23 |
| TPC-DS Q51    |                 808.51 |                 965.26 |                1055.20 |
| TPC-DS Q52    |                 108.66 |                 105.80 |                 123.86 |
| TPC-DS Q53    |                 146.46 |                 142.32 |                 146.64 |
| TPC-DS Q54    |                  78.09 |                  77.99 |                  63.71 |
| TPC-DS Q55    |                 103.78 |                 102.24 |                 101.15 |
| TPC-DS Q56    |                 363.31 |                 488.52 |                 386.42 |
| TPC-DS Q57    |                 907.41 |                 885.79 |                 943.22 |
| TPC-DS Q58    |                 355.85 |                 423.62 |                 376.31 |
| TPC-DS Q59    |                 500.94 |                 542.48 |                 725.25 |
| TPC-DS Q60    |                 328.00 |                 343.75 |                 346.74 |
| TPC-DS Q61    |                 122.14 |                 135.53 |                 131.47 |
| TPC-DS Q62    |                  95.84 |                  97.75 |                  95.99 |
| TPC-DS Q63    |                 137.91 |                 141.87 |                 187.86 |
| TPC-DS Q64    |                 892.86 |                 777.70 |                 763.23 |
| TPC-DS Q65    |                 631.97 |                 659.88 |                 709.42 |
| TPC-DS Q66    |                 184.98 |                 182.36 |                 197.14 |
| TPC-DS Q67    |                3008.39 |                3362.93 |                3334.00 |
| TPC-DS Q68    |                  35.17 |                  32.39 |                  43.99 |
| TPC-DS Q69    |                 344.66 |                 389.09 |                 461.66 |
| TPC-DS Q70    |                 410.40 |                 470.17 |                 695.47 |
| TPC-DS Q71    |                 324.98 |                 282.12 |                 324.90 |
| TPC-DS Q72    |                 876.03 |                 876.63 |                1016.51 |
| TPC-DS Q73    |                  26.48 |                  19.76 |                  24.47 |
| TPC-DS Q74    |                1042.27 |                1057.04 |                1127.20 |
| TPC-DS Q75    |                 684.08 |                 825.10 |                 743.57 |
| TPC-DS Q76    |                 237.41 |                 224.02 |                 232.40 |
| TPC-DS Q77    |                 312.67 |                 316.58 |                 336.72 |
| TPC-DS Q78    |                1207.23 |                1124.55 |                1229.87 |
| TPC-DS Q79    |                 155.35 |                 152.88 |                 152.27 |
| TPC-DS Q80    |                 411.76 |                 412.33 |                 412.17 |
| TPC-DS Q81    |               39556.15 |               55494.83 |               38678.69 |
| TPC-DS Q82    |                 400.26 |                 418.83 |                 422.82 |
| TPC-DS Q83    |                  96.66 |                  86.83 |                  81.75 |
| TPC-DS Q84    |                  78.41 |                  76.55 |                  77.53 |
| TPC-DS Q85    |                 315.34 |                 328.99 |                 336.38 |
| TPC-DS Q86    |                 204.45 |                 210.82 |                 241.21 |
| TPC-DS Q87    |                 902.99 |                 890.76 |                 951.29 |
| TPC-DS Q88    |                2448.51 |                2370.98 |                2645.40 |
| TPC-DS Q89    |                 146.95 |                 155.80 |                 165.99 |
| TPC-DS Q90    |                 111.18 |                 107.27 |                 118.33 |
| TPC-DS Q91    |                 134.65 |                 132.65 |                 140.69 |
| TPC-DS Q92    |                  54.67 |                  52.06 |                  53.95 |
| TPC-DS Q93    |                 282.56 |                 264.38 |                 275.05 |
| TPC-DS Q94    |                 857.14 |                 150.95 |                 151.80 |
| TPC-DS Q95    |                3315.11 |                3104.05 |                3257.47 |
| TPC-DS Q96    |                 109.85 |                 110.62 |                 114.23 |
| TPC-DS Q97    |                 392.03 |                 407.21 |                 413.70 |
| TPC-DS Q98    |                 162.26 |                 154.26 |                 164.32 |
| TPC-DS Q99    |                 208.83 |                 218.82 |                 205.01 |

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
* Duration: 967s 
* Code: 1796842974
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
  * disk:1132335
  * datadisk:5792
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
    * code:1796842974
* postgresql-1-2-1-1-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1146636
  * datadisk:5792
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
    * code:1796842974

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: PostgreSQL-1-2

### Data Parameters of Reused Volumes
* PostgreSQL-1: DDL values of the volume: index_method=btree
* PostgreSQL-1: loading values of the volume: script=Schema, indexing=Index_and_Constraints_and_Statistics

### Ingestion
* PostgreSQL-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1796842974-79668749f6-jrlsh: 0
* bexhoma-sut-postgresql-1-1796842974-7c586f9b79-p8zbr: 0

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
| PostgreSQL-1-1 |                1 |    1 |       93.00 |           3.00 |            0.00 |         39.00 |           41.00 |              8 |         0 |             | None           |             0 | False         |               38.71 | False               |
| PostgreSQL-1-2 |                2 |    1 |       93.00 |           3.00 |            0.00 |         39.00 |           41.00 |              8 |         0 |             | None           |             0 | False         |               38.71 | True                |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        157 |            0.36 |            10378.10 |           2270.06 |          -1 |
| postgresql-1-2-1-1-1 | postgresql-1-2-1 | postgresql-1-2-1-1 |                2 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        147 |            0.33 |            11166.68 |           2424.49 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        157 |            0.36 |            10378.10 |           2270.06 |          -1 |
| postgresql-1-2-1 | postgresql-1-2-1 |                2 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        147 |            0.33 |            11166.68 |           2424.49 |          -1 |

#### Query Completion per Phase

| phase            |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:-----------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| postgresql-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |
| postgresql-1-2-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   postgresql-1-1-1-1-1 |   postgresql-1-2-1-1-1 |
|:--------------|-----------------------:|-----------------------:|
| TPC-DS Q1     |                 125.92 |                 209.36 |
| TPC-DS Q2     |                 383.97 |                 490.58 |
| TPC-DS Q3     |                 108.92 |                 268.96 |
| TPC-DS Q4     |                6961.05 |                6856.33 |
| TPC-DS Q5     |                 518.79 |                 612.06 |
| TPC-DS Q6     |               61141.55 |               55286.90 |
| TPC-DS Q7     |                 329.64 |                 396.44 |
| TPC-DS Q8     |                  68.33 |                  54.48 |
| TPC-DS Q9     |                2264.01 |                2146.10 |
| TPC-DS Q10    |                1155.99 |                3772.75 |
| TPC-DS Q11    |                3772.86 |                3488.31 |
| TPC-DS Q12    |                  94.49 |                  63.90 |
| TPC-DS Q13    |                 588.02 |                 536.52 |
| TPC-DS Q14a+b |                2508.55 |                2420.31 |
| TPC-DS Q15    |                 115.66 |                 103.34 |
| TPC-DS Q16    |                 222.52 |                 227.71 |
| TPC-DS Q17    |                 281.53 |                 299.82 |
| TPC-DS Q18    |                 381.63 |                 389.08 |
| TPC-DS Q19    |                 130.20 |                 134.78 |
| TPC-DS Q20    |                  92.78 |                  91.64 |
| TPC-DS Q21    |                 269.91 |                 336.18 |
| TPC-DS Q22    |                4039.11 |                3078.27 |
| TPC-DS Q23a+b |                4533.61 |                3861.43 |
| TPC-DS Q24a+b |                 109.92 |                 102.80 |
| TPC-DS Q25    |                 279.79 |                 281.49 |
| TPC-DS Q26    |                 219.18 |                 227.19 |
| TPC-DS Q27    |                 349.98 |                 336.94 |
| TPC-DS Q28    |                1563.16 |                1459.67 |
| TPC-DS Q29    |                 614.39 |                 277.96 |
| TPC-DS Q30    |                9848.29 |                8242.43 |
| TPC-DS Q31    |                1557.17 |                1396.39 |
| TPC-DS Q32    |                  72.98 |                  68.38 |
| TPC-DS Q33    |                 346.97 |                 333.89 |
| TPC-DS Q34    |                  23.12 |                  22.30 |
| TPC-DS Q35    |                1294.95 |                1026.30 |
| TPC-DS Q36    |                 286.90 |                 300.24 |
| TPC-DS Q37    |                 358.19 |                 383.61 |
| TPC-DS Q38    |                 859.61 |                 929.29 |
| TPC-DS Q39a+b |                2360.87 |                2231.01 |
| TPC-DS Q40    |                 113.06 |                 105.70 |
| TPC-DS Q41    |                 870.11 |                 819.82 |
| TPC-DS Q42    |                 158.20 |                 101.14 |
| TPC-DS Q43    |                  37.50 |                  40.72 |
| TPC-DS Q44    |                   2.92 |                   5.15 |
| TPC-DS Q45    |                 153.30 |                  70.33 |
| TPC-DS Q46    |                  46.33 |                  30.27 |
| TPC-DS Q47    |                1667.93 |                1697.58 |
| TPC-DS Q48    |                 552.18 |                 492.52 |
| TPC-DS Q49    |                 525.76 |                 494.97 |
| TPC-DS Q50    |                 459.89 |                 331.14 |
| TPC-DS Q51    |                 792.94 |                 745.68 |
| TPC-DS Q52    |                  99.51 |                  96.06 |
| TPC-DS Q53    |                 127.91 |                 118.28 |
| TPC-DS Q54    |                  75.09 |                  68.01 |
| TPC-DS Q55    |                  94.73 |                  97.53 |
| TPC-DS Q56    |                 306.93 |                 385.22 |
| TPC-DS Q57    |                 766.84 |                1377.62 |
| TPC-DS Q58    |                 356.24 |                 366.87 |
| TPC-DS Q59    |                 501.31 |                 443.38 |
| TPC-DS Q60    |                 393.16 |                 368.72 |
| TPC-DS Q61    |                 124.05 |                 125.31 |
| TPC-DS Q62    |                 110.13 |                 105.75 |
| TPC-DS Q63    |                 139.24 |                 123.39 |
| TPC-DS Q64    |                 885.60 |                 633.20 |
| TPC-DS Q65    |                 917.69 |                 538.50 |
| TPC-DS Q66    |                 192.73 |                 192.31 |
| TPC-DS Q67    |                3055.13 |                3153.10 |
| TPC-DS Q68    |                  36.85 |                  34.20 |
| TPC-DS Q69    |                 327.55 |                 301.38 |
| TPC-DS Q70    |                 404.93 |                 366.73 |
| TPC-DS Q71    |                 293.78 |                 519.13 |
| TPC-DS Q72    |                1329.43 |                 908.51 |
| TPC-DS Q73    |                  23.43 |                  23.63 |
| TPC-DS Q74    |                 952.54 |                 813.78 |
| TPC-DS Q75    |                 679.00 |                 563.16 |
| TPC-DS Q76    |                 265.49 |                 202.15 |
| TPC-DS Q77    |                 338.96 |                 276.46 |
| TPC-DS Q78    |                1237.61 |                 951.68 |
| TPC-DS Q79    |                 128.02 |                 109.49 |
| TPC-DS Q80    |                 569.81 |                 343.20 |
| TPC-DS Q81    |                8125.78 |                6406.57 |
| TPC-DS Q82    |                 401.45 |                 333.31 |
| TPC-DS Q83    |                  79.95 |                  64.56 |
| TPC-DS Q84    |                  78.92 |                  64.80 |
| TPC-DS Q85    |                 358.56 |                 257.02 |
| TPC-DS Q86    |                 184.78 |                 168.09 |
| TPC-DS Q87    |                 950.22 |                 764.93 |
| TPC-DS Q88    |                2891.44 |                1972.31 |
| TPC-DS Q89    |                  26.56 |                  24.58 |
| TPC-DS Q90    |                 117.45 |                  94.88 |
| TPC-DS Q91    |                 146.79 |                 116.02 |
| TPC-DS Q92    |                  46.45 |                  37.20 |
| TPC-DS Q93    |                 252.85 |                 201.19 |
| TPC-DS Q94    |                 150.58 |                 147.17 |
| TPC-DS Q95    |                3401.55 |                2618.07 |
| TPC-DS Q96    |                 103.42 |                  91.87 |
| TPC-DS Q97    |                 408.39 |                 336.94 |
| TPC-DS Q98    |                 151.16 |                 135.15 |
| TPC-DS Q99    |                 203.93 |                 158.43 |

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
* Duration: 2059s 
* Code: 1796844005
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
  * disk:1170907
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
    * code:1796844005
* postgresql-1-1-2-1-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1111423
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
    * code:1796844005

### Reused Storage
* loading skipped, loading times inherited from an earlier experiment: PostgreSQL-1

### Data Parameters of Reused Volumes
* PostgreSQL-1: loading values of the volume: script=Schema, indexing=Index_and_Constraints_and_Statistics
* no label on the volume (loaded before the labels existed), assumed as requested: PostgreSQL-1 index_method

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1796844005-7d57654987-vqctz: 0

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
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |              429 |                 429 |       1035 |            0.06 |           669468.48 |          14921.74 |          -1 |
| postgresql-1-1-2-1-1 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       1 | 10.00 |              429 |                 429 |        694 |            0.06 |           677622.05 |          22253.60 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |              429 |                 429 |       1035 |            0.06 |           669468.48 |          14921.74 |          -1 |
| postgresql-1-1-2 | postgresql-1-1-2 |                1 |        2 |               1 |           1 | 10.00 |              429 |                 429 |        694 |            0.06 |           677622.05 |          22253.60 |          -1 |

#### Query Completion per Phase

| phase            |   pods | statistics_tab about call_center.cc_call_center_sk - all   | statistics_tab about call_center.cc_call_center_id - all   | statistics_tab about call_center.cc_rec_start_date - all   | statistics_tab about call_center.cc_rec_end_date - all   | statistics_tab about call_center.cc_closed_date_sk - all   | statistics_tab about call_center.cc_open_date_sk - all   | statistics_tab about call_center.cc_name - all   | statistics_tab about call_center.cc_class - all   | statistics_tab about call_center.cc_employees - all   | statistics_tab about call_center.cc_sq_ft - all   | statistics_tab about call_center.cc_hours - all   | statistics_tab about call_center.cc_manager - all   | statistics_tab about call_center.cc_mkt_id - all   | statistics_tab about call_center.cc_mkt_class - all   | statistics_tab about call_center.cc_mkt_desc - all   | statistics_tab about call_center.cc_market_manager - all   | statistics_tab about call_center.cc_division - all   | statistics_tab about call_center.cc_division_name - all   | statistics_tab about call_center.cc_company - all   | statistics_tab about call_center.cc_company_name - all   | statistics_tab about call_center.cc_street_number - all   | statistics_tab about call_center.cc_street_name - all   | statistics_tab about call_center.cc_street_type - all   | statistics_tab about call_center.cc_suite_number - all   | statistics_tab about call_center.cc_city - all   | statistics_tab about call_center.cc_county - all   | statistics_tab about call_center.cc_state - all   | statistics_tab about call_center.cc_zip - all   | statistics_tab about call_center.cc_country - all   | statistics_tab about call_center.cc_gmt_offset - all   | statistics_tab about call_center.cc_tax_percentage - all   | statistics_tab about catalog_page.cp_catalog_page_sk - all   | statistics_tab about catalog_page.cp_catalog_page_id - all   | statistics_tab about catalog_page.cp_start_date_sk - all   | statistics_tab about catalog_page.cp_end_date_sk - all   | statistics_tab about catalog_page.cp_department - all   | statistics_tab about catalog_page.cp_catalog_number - all   | statistics_tab about catalog_page.cp_catalog_page_number - all   | statistics_tab about catalog_page.cp_description - all   | statistics_tab about catalog_page.cp_type - all   | statistics_tab about catalog_returns.cr_returned_date_sk - all   | statistics_tab about catalog_returns.cr_returned_time_sk - all   | statistics_tab about catalog_returns.cr_item_sk - all   | statistics_tab about catalog_returns.cr_refunded_customer_sk - all   | statistics_tab about catalog_returns.cr_refunded_cdemo_sk - all   | statistics_tab about catalog_returns.cr_refunded_hdemo_sk - all   | statistics_tab about catalog_returns.cr_refunded_addr_sk - all   | statistics_tab about catalog_returns.cr_returning_customer_sk - all   | statistics_tab about catalog_returns.cr_returning_cdemo_sk - all   | statistics_tab about catalog_returns.cr_returning_hdemo_sk - all   | statistics_tab about catalog_returns.cr_returning_addr_sk - all   | statistics_tab about catalog_returns.cr_call_center_sk - all   | statistics_tab about catalog_returns.cr_catalog_page_sk - all   | statistics_tab about catalog_returns.cr_ship_mode_sk - all   | statistics_tab about catalog_returns.cr_warehouse_sk - all   | statistics_tab about catalog_returns.cr_reason_sk - all   | statistics_tab about catalog_returns.cr_order_number - all   | statistics_tab about catalog_returns.cr_return_quantity - all   | statistics_tab about catalog_returns.cr_return_amount - all   | statistics_tab about catalog_returns.cr_return_tax - all   | statistics_tab about catalog_returns.cr_return_amt_inc_tax - all   | statistics_tab about catalog_returns.cr_fee - all   | statistics_tab about catalog_returns.cr_return_ship_cost - all   | statistics_tab about catalog_returns.cr_refunded_cash - all   | statistics_tab about catalog_returns.cr_reversed_charge - all   | statistics_tab about catalog_returns.cr_store_credit - all   | statistics_tab about catalog_returns.cr_net_loss - all   | statistics_tab about catalog_sales.cs_sold_date_sk - all   | statistics_tab about catalog_sales.cs_sold_time_sk - all   | statistics_tab about catalog_sales.cs_ship_date_sk - all   | statistics_tab about catalog_sales.cs_bill_customer_sk - all   | statistics_tab about catalog_sales.cs_bill_cdemo_sk - all   | statistics_tab about catalog_sales.cs_bill_hdemo_sk - all   | statistics_tab about catalog_sales.cs_bill_addr_sk - all   | statistics_tab about catalog_sales.cs_ship_customer_sk - all   | statistics_tab about catalog_sales.cs_ship_cdemo_sk - all   | statistics_tab about catalog_sales.cs_ship_hdemo_sk - all   | statistics_tab about catalog_sales.cs_ship_addr_sk - all   | statistics_tab about catalog_sales.cs_call_center_sk - all   | statistics_tab about catalog_sales.cs_catalog_page_sk - all   | statistics_tab about catalog_sales.cs_ship_mode_sk - all   | statistics_tab about catalog_sales.cs_warehouse_sk - all   | statistics_tab about catalog_sales.cs_item_sk - all   | statistics_tab about catalog_sales.cs_promo_sk - all   | statistics_tab about catalog_sales.cs_order_number - all   | statistics_tab about catalog_sales.cs_quantity - all   | statistics_tab about catalog_sales.cs_wholesale_cost - all   | statistics_tab about catalog_sales.cs_list_price - all   | statistics_tab about catalog_sales.cs_sales_price - all   | statistics_tab about catalog_sales.cs_ext_discount_amt - all   | statistics_tab about catalog_sales.cs_ext_sales_price - all   | statistics_tab about catalog_sales.cs_ext_wholesale_cost - all   | statistics_tab about catalog_sales.cs_ext_list_price - all   | statistics_tab about catalog_sales.cs_ext_tax - all   | statistics_tab about catalog_sales.cs_coupon_amt - all   | statistics_tab about catalog_sales.cs_ext_ship_cost - all   | statistics_tab about catalog_sales.cs_net_paid - all   | statistics_tab about catalog_sales.cs_net_paid_inc_tax - all   | statistics_tab about catalog_sales.cs_net_paid_inc_ship - all   | statistics_tab about catalog_sales.cs_net_paid_inc_ship_tax - all   | statistics_tab about catalog_sales.cs_net_profit - all   | statistics_tab about customer.c_customer_sk - all   | statistics_tab about customer.c_customer_id - all   | statistics_tab about customer.c_current_cdemo_sk - all   | statistics_tab about customer.c_current_hdemo_sk - all   | statistics_tab about customer.c_current_addr_sk - all   | statistics_tab about customer.c_first_shipto_date_sk - all   | statistics_tab about customer.c_first_sales_date_sk - all   | statistics_tab about customer.c_salutation - all   | statistics_tab about customer.c_first_name - all   | statistics_tab about customer.c_last_name - all   | statistics_tab about customer.c_preferred_cust_flag - all   | statistics_tab about customer.c_birth_day - all   | statistics_tab about customer.c_birth_month - all   | statistics_tab about customer.c_birth_year - all   | statistics_tab about customer.c_birth_country - all   | statistics_tab about customer.c_login - all   | statistics_tab about customer.c_email_address - all   | statistics_tab about customer.c_last_review_date - all   | statistics_tab about customer_address.ca_address_sk - all   | statistics_tab about customer_address.ca_address_id - all   | statistics_tab about customer_address.ca_street_number - all   | statistics_tab about customer_address.ca_street_name - all   | statistics_tab about customer_address.ca_street_type - all   | statistics_tab about customer_address.ca_suite_number - all   | statistics_tab about customer_address.ca_city - all   | statistics_tab about customer_address.ca_county - all   | statistics_tab about customer_address.ca_state - all   | statistics_tab about customer_address.ca_zip - all   | statistics_tab about customer_address.ca_country - all   | statistics_tab about customer_address.ca_gmt_offset - all   | statistics_tab about customer_address.ca_location_type - all   | statistics_tab about customer_demographics.cd_demo_sk - all   | statistics_tab about customer_demographics.cd_gender - all   | statistics_tab about customer_demographics.cd_marital_status - all   | statistics_tab about customer_demographics.cd_education_status - all   | statistics_tab about customer_demographics.cd_purchase_estimate - all   | statistics_tab about customer_demographics.cd_credit_rating - all   | statistics_tab about customer_demographics.cd_dep_count - all   | statistics_tab about customer_demographics.cd_dep_employed_count - all   | statistics_tab about customer_demographics.cd_dep_college_count - all   | statistics_tab about date_dim.d_date_sk - all   | statistics_tab about date_dim.d_date_id - all   | statistics_tab about date_dim.d_date - all   | statistics_tab about date_dim.d_month_seq - all   | statistics_tab about date_dim.d_week_seq - all   | statistics_tab about date_dim.d_quarter_seq - all   | statistics_tab about date_dim.d_year - all   | statistics_tab about date_dim.d_dow - all   | statistics_tab about date_dim.d_moy - all   | statistics_tab about date_dim.d_dom - all   | statistics_tab about date_dim.d_qoy - all   | statistics_tab about date_dim.d_fy_year - all   | statistics_tab about date_dim.d_fy_quarter_seq - all   | statistics_tab about date_dim.d_fy_week_seq - all   | statistics_tab about date_dim.d_day_name - all   | statistics_tab about date_dim.d_quarter_name - all   | statistics_tab about date_dim.d_holiday - all   | statistics_tab about date_dim.d_weekend - all   | statistics_tab about date_dim.d_following_holiday - all   | statistics_tab about date_dim.d_first_dom - all   | statistics_tab about date_dim.d_last_dom - all   | statistics_tab about date_dim.d_same_day_ly - all   | statistics_tab about date_dim.d_same_day_lq - all   | statistics_tab about date_dim.d_current_day - all   | statistics_tab about date_dim.d_current_week - all   | statistics_tab about date_dim.d_current_month - all   | statistics_tab about date_dim.d_current_quarter - all   | statistics_tab about date_dim.d_current_year - all   | statistics_tab about dbgen_version.dv_version - all   | statistics_tab about dbgen_version.dv_create_date - all   | statistics_tab about dbgen_version.dv_create_time - all   | statistics_tab about dbgen_version.dv_cmdline_args - all   | statistics_tab about household_demographics.hd_demo_sk - all   | statistics_tab about household_demographics.hd_income_band_sk - all   | statistics_tab about household_demographics.hd_buy_potential - all   | statistics_tab about household_demographics.hd_dep_count - all   | statistics_tab about household_demographics.hd_vehicle_count - all   | statistics_tab about income_band.ib_income_band_sk - all   | statistics_tab about income_band.ib_lower_bound - all   | statistics_tab about income_band.ib_upper_bound - all   | statistics_tab about inventory.inv_date_sk - all   | statistics_tab about inventory.inv_item_sk - all   | statistics_tab about inventory.inv_warehouse_sk - all   | statistics_tab about inventory.inv_quantity_on_hand - all   | statistics_tab about item.i_item_sk - all   | statistics_tab about item.i_item_id - all   | statistics_tab about item.i_rec_start_date - all   | statistics_tab about item.i_rec_end_date - all   | statistics_tab about item.i_item_desc - all   | statistics_tab about item.i_current_price - all   | statistics_tab about item.i_wholesale_cost - all   | statistics_tab about item.i_brand_id - all   | statistics_tab about item.i_brand - all   | statistics_tab about item.i_class_id - all   | statistics_tab about item.i_class - all   | statistics_tab about item.i_category_id - all   | statistics_tab about item.i_category - all   | statistics_tab about item.i_manufact_id - all   | statistics_tab about item.i_manufact - all   | statistics_tab about item.i_size - all   | statistics_tab about item.i_formulation - all   | statistics_tab about item.i_color - all   | statistics_tab about item.i_units - all   | statistics_tab about item.i_container - all   | statistics_tab about item.i_manager_id - all   | statistics_tab about item.i_product_name - all   | statistics_tab about promotion.p_promo_sk - all   | statistics_tab about promotion.p_promo_id - all   | statistics_tab about promotion.p_start_date_sk - all   | statistics_tab about promotion.p_end_date_sk - all   | statistics_tab about promotion.p_item_sk - all   | statistics_tab about promotion.p_cost - all   | statistics_tab about promotion.p_response_target - all   | statistics_tab about promotion.p_promo_name - all   | statistics_tab about promotion.p_channel_dmail - all   | statistics_tab about promotion.p_channel_email - all   | statistics_tab about promotion.p_channel_catalog - all   | statistics_tab about promotion.p_channel_tv - all   | statistics_tab about promotion.p_channel_radio - all   | statistics_tab about promotion.p_channel_press - all   | statistics_tab about promotion.p_channel_event - all   | statistics_tab about promotion.p_channel_demo - all   | statistics_tab about promotion.p_channel_details - all   | statistics_tab about promotion.p_purpose - all   | statistics_tab about promotion.p_discount_active - all   | statistics_tab about reason.r_reason_sk - all   | statistics_tab about reason.r_reason_id - all   | statistics_tab about reason.r_reason_desc - all   | statistics_tab about ship_mode.sm_ship_mode_sk - all   | statistics_tab about ship_mode.sm_ship_mode_id - all   | statistics_tab about ship_mode.sm_type - all   | statistics_tab about ship_mode.sm_code - all   | statistics_tab about ship_mode.sm_carrier - all   | statistics_tab about ship_mode.sm_contract - all   | statistics_tab about store.s_store_sk - all   | statistics_tab about store.s_store_id - all   | statistics_tab about store.s_rec_start_date - all   | statistics_tab about store.s_rec_end_date - all   | statistics_tab about store.s_closed_date_sk - all   | statistics_tab about store.s_store_name - all   | statistics_tab about store.s_number_employees - all   | statistics_tab about store.s_floor_space - all   | statistics_tab about store.s_hours - all   | statistics_tab about store.s_manager - all   | statistics_tab about store.s_market_id - all   | statistics_tab about store.s_geography_class - all   | statistics_tab about store.s_market_desc - all   | statistics_tab about store.s_market_manager - all   | statistics_tab about store.s_division_id - all   | statistics_tab about store.s_division_name - all   | statistics_tab about store.s_company_id - all   | statistics_tab about store.s_company_name - all   | statistics_tab about store.s_street_number - all   | statistics_tab about store.s_street_name - all   | statistics_tab about store.s_street_type - all   | statistics_tab about store.s_suite_number - all   | statistics_tab about store.s_city - all   | statistics_tab about store.s_county - all   | statistics_tab about store.s_state - all   | statistics_tab about store.s_zip - all   | statistics_tab about store.s_country - all   | statistics_tab about store.s_gmt_offset - all   | statistics_tab about store.s_tax_precentage - all   | statistics_tab about store_returns.sr_returned_date_sk - all   | statistics_tab about store_returns.sr_return_time_sk - all   | statistics_tab about store_returns.sr_item_sk - all   | statistics_tab about store_returns.sr_customer_sk - all   | statistics_tab about store_returns.sr_cdemo_sk - all   | statistics_tab about store_returns.sr_hdemo_sk - all   | statistics_tab about store_returns.sr_addr_sk - all   | statistics_tab about store_returns.sr_store_sk - all   | statistics_tab about store_returns.sr_reason_sk - all   | statistics_tab about store_returns.sr_ticket_number - all   | statistics_tab about store_returns.sr_return_quantity - all   | statistics_tab about store_returns.sr_return_amt - all   | statistics_tab about store_returns.sr_return_tax - all   | statistics_tab about store_returns.sr_return_amt_inc_tax - all   | statistics_tab about store_returns.sr_fee - all   | statistics_tab about store_returns.sr_return_ship_cost - all   | statistics_tab about store_returns.sr_refunded_cash - all   | statistics_tab about store_returns.sr_reversed_charge - all   | statistics_tab about store_returns.sr_store_credit - all   | statistics_tab about store_returns.sr_net_loss - all   | statistics_tab about store_sales.ss_sold_date_sk - all   | statistics_tab about store_sales.ss_sold_time_sk - all   | statistics_tab about store_sales.ss_item_sk - all   | statistics_tab about store_sales.ss_customer_sk - all   | statistics_tab about store_sales.ss_cdemo_sk - all   | statistics_tab about store_sales.ss_hdemo_sk - all   | statistics_tab about store_sales.ss_addr_sk - all   | statistics_tab about store_sales.ss_store_sk - all   | statistics_tab about store_sales.ss_promo_sk - all   | statistics_tab about store_sales.ss_ticket_number - all   | statistics_tab about store_sales.ss_quantity - all   | statistics_tab about store_sales.ss_wholesale_cost - all   | statistics_tab about store_sales.ss_list_price - all   | statistics_tab about store_sales.ss_sales_price - all   | statistics_tab about store_sales.ss_ext_discount_amt - all   | statistics_tab about store_sales.ss_ext_sales_price - all   | statistics_tab about store_sales.ss_ext_wholesale_cost - all   | statistics_tab about store_sales.ss_ext_list_price - all   | statistics_tab about store_sales.ss_ext_tax - all   | statistics_tab about store_sales.ss_coupon_amt - all   | statistics_tab about store_sales.ss_net_paid - all   | statistics_tab about store_sales.ss_net_paid_inc_tax - all   | statistics_tab about store_sales.ss_net_profit - all   | statistics_tab about time_dim.t_time_sk - all   | statistics_tab about time_dim.t_time_id - all   | statistics_tab about time_dim.t_time - all   | statistics_tab about time_dim.t_hour - all   | statistics_tab about time_dim.t_minute - all   | statistics_tab about time_dim.t_second - all   | statistics_tab about time_dim.t_am_pm - all   | statistics_tab about time_dim.t_shift - all   | statistics_tab about time_dim.t_sub_shift - all   | statistics_tab about time_dim.t_meal_time - all   | statistics_tab about warehouse.w_warehouse_sk - all   | statistics_tab about warehouse.w_warehouse_id - all   | statistics_tab about warehouse.w_warehouse_name - all   | statistics_tab about warehouse.w_warehouse_sq_ft - all   | statistics_tab about warehouse.w_street_number - all   | statistics_tab about warehouse.w_street_name - all   | statistics_tab about warehouse.w_street_type - all   | statistics_tab about warehouse.w_suite_number - all   | statistics_tab about warehouse.w_city - all   | statistics_tab about warehouse.w_county - all   | statistics_tab about warehouse.w_state - all   | statistics_tab about warehouse.w_zip - all   | statistics_tab about warehouse.w_country - all   | statistics_tab about warehouse.w_gmt_offset - all   | statistics_tab about web_page.wp_web_page_sk - all   | statistics_tab about web_page.wp_web_page_id - all   | statistics_tab about web_page.wp_rec_start_date - all   | statistics_tab about web_page.wp_rec_end_date - all   | statistics_tab about web_page.wp_creation_date_sk - all   | statistics_tab about web_page.wp_access_date_sk - all   | statistics_tab about web_page.wp_autogen_flag - all   | statistics_tab about web_page.wp_customer_sk - all   | statistics_tab about web_page.wp_url - all   | statistics_tab about web_page.wp_type - all   | statistics_tab about web_page.wp_char_count - all   | statistics_tab about web_page.wp_link_count - all   | statistics_tab about web_page.wp_image_count - all   | statistics_tab about web_page.wp_max_ad_count - all   | statistics_tab about web_returns.wr_returned_date_sk - all   | statistics_tab about web_returns.wr_returned_time_sk - all   | statistics_tab about web_returns.wr_item_sk - all   | statistics_tab about web_returns.wr_refunded_customer_sk - all   | statistics_tab about web_returns.wr_refunded_cdemo_sk - all   | statistics_tab about web_returns.wr_refunded_hdemo_sk - all   | statistics_tab about web_returns.wr_refunded_addr_sk - all   | statistics_tab about web_returns.wr_returning_customer_sk - all   | statistics_tab about web_returns.wr_returning_cdemo_sk - all   | statistics_tab about web_returns.wr_returning_hdemo_sk - all   | statistics_tab about web_returns.wr_returning_addr_sk - all   | statistics_tab about web_returns.wr_web_page_sk - all   | statistics_tab about web_returns.wr_reason_sk - all   | statistics_tab about web_returns.wr_order_number - all   | statistics_tab about web_returns.wr_return_quantity - all   | statistics_tab about web_returns.wr_return_amt - all   | statistics_tab about web_returns.wr_return_tax - all   | statistics_tab about web_returns.wr_return_amt_inc_tax - all   | statistics_tab about web_returns.wr_fee - all   | statistics_tab about web_returns.wr_return_ship_cost - all   | statistics_tab about web_returns.wr_refunded_cash - all   | statistics_tab about web_returns.wr_reversed_charge - all   | statistics_tab about web_returns.wr_account_credit - all   | statistics_tab about web_returns.wr_net_loss - all   | statistics_tab about web_sales.ws_sold_date_sk - all   | statistics_tab about web_sales.ws_sold_time_sk - all   | statistics_tab about web_sales.ws_ship_date_sk - all   | statistics_tab about web_sales.ws_item_sk - all   | statistics_tab about web_sales.ws_bill_customer_sk - all   | statistics_tab about web_sales.ws_bill_cdemo_sk - all   | statistics_tab about web_sales.ws_bill_hdemo_sk - all   | statistics_tab about web_sales.ws_bill_addr_sk - all   | statistics_tab about web_sales.ws_ship_customer_sk - all   | statistics_tab about web_sales.ws_ship_cdemo_sk - all   | statistics_tab about web_sales.ws_ship_hdemo_sk - all   | statistics_tab about web_sales.ws_ship_addr_sk - all   | statistics_tab about web_sales.ws_web_page_sk - all   | statistics_tab about web_sales.ws_web_site_sk - all   | statistics_tab about web_sales.ws_ship_mode_sk - all   | statistics_tab about web_sales.ws_warehouse_sk - all   | statistics_tab about web_sales.ws_promo_sk - all   | statistics_tab about web_sales.ws_order_number - all   | statistics_tab about web_sales.ws_quantity - all   | statistics_tab about web_sales.ws_wholesale_cost - all   | statistics_tab about web_sales.ws_list_price - all   | statistics_tab about web_sales.ws_sales_price - all   | statistics_tab about web_sales.ws_ext_discount_amt - all   | statistics_tab about web_sales.ws_ext_sales_price - all   | statistics_tab about web_sales.ws_ext_wholesale_cost - all   | statistics_tab about web_sales.ws_ext_list_price - all   | statistics_tab about web_sales.ws_ext_tax - all   | statistics_tab about web_sales.ws_coupon_amt - all   | statistics_tab about web_sales.ws_ext_ship_cost - all   | statistics_tab about web_sales.ws_net_paid - all   | statistics_tab about web_sales.ws_net_paid_inc_tax - all   | statistics_tab about web_sales.ws_net_paid_inc_ship - all   | statistics_tab about web_sales.ws_net_paid_inc_ship_tax - all   | statistics_tab about web_sales.ws_net_profit - all   | statistics_tab about web_site.web_site_sk - all   | statistics_tab about web_site.web_site_id - all   | statistics_tab about web_site.web_rec_start_date - all   | statistics_tab about web_site.web_rec_end_date - all   | statistics_tab about web_site.web_name - all   | statistics_tab about web_site.web_open_date_sk - all   | statistics_tab about web_site.web_close_date_sk - all   | statistics_tab about web_site.web_class - all   | statistics_tab about web_site.web_manager - all   | statistics_tab about web_site.web_mkt_id - all   | statistics_tab about web_site.web_mkt_class - all   | statistics_tab about web_site.web_mkt_desc - all   | statistics_tab about web_site.web_market_manager - all   | statistics_tab about web_site.web_company_id - all   | statistics_tab about web_site.web_company_name - all   | statistics_tab about web_site.web_street_number - all   | statistics_tab about web_site.web_street_name - all   | statistics_tab about web_site.web_street_type - all   | statistics_tab about web_site.web_suite_number - all   | statistics_tab about web_site.web_city - all   | statistics_tab about web_site.web_county - all   | statistics_tab about web_site.web_state - all   | statistics_tab about web_site.web_zip - all   | statistics_tab about web_site.web_country - all   | statistics_tab about web_site.web_gmt_offset - all   | statistics_tab about web_site.web_tax_percentage - all   | complete   |
|:-----------------|-------:|:-----------------------------------------------------------|:-----------------------------------------------------------|:-----------------------------------------------------------|:---------------------------------------------------------|:-----------------------------------------------------------|:---------------------------------------------------------|:-------------------------------------------------|:--------------------------------------------------|:------------------------------------------------------|:--------------------------------------------------|:--------------------------------------------------|:----------------------------------------------------|:---------------------------------------------------|:------------------------------------------------------|:-----------------------------------------------------|:-----------------------------------------------------------|:-----------------------------------------------------|:----------------------------------------------------------|:----------------------------------------------------|:---------------------------------------------------------|:----------------------------------------------------------|:--------------------------------------------------------|:--------------------------------------------------------|:---------------------------------------------------------|:-------------------------------------------------|:---------------------------------------------------|:--------------------------------------------------|:------------------------------------------------|:----------------------------------------------------|:-------------------------------------------------------|:-----------------------------------------------------------|:-------------------------------------------------------------|:-------------------------------------------------------------|:-----------------------------------------------------------|:---------------------------------------------------------|:--------------------------------------------------------|:------------------------------------------------------------|:-----------------------------------------------------------------|:---------------------------------------------------------|:--------------------------------------------------|:-----------------------------------------------------------------|:-----------------------------------------------------------------|:--------------------------------------------------------|:---------------------------------------------------------------------|:------------------------------------------------------------------|:------------------------------------------------------------------|:-----------------------------------------------------------------|:----------------------------------------------------------------------|:-------------------------------------------------------------------|:-------------------------------------------------------------------|:------------------------------------------------------------------|:---------------------------------------------------------------|:----------------------------------------------------------------|:-------------------------------------------------------------|:-------------------------------------------------------------|:----------------------------------------------------------|:-------------------------------------------------------------|:----------------------------------------------------------------|:--------------------------------------------------------------|:-----------------------------------------------------------|:-------------------------------------------------------------------|:----------------------------------------------------|:-----------------------------------------------------------------|:--------------------------------------------------------------|:----------------------------------------------------------------|:-------------------------------------------------------------|:---------------------------------------------------------|:-----------------------------------------------------------|:-----------------------------------------------------------|:-----------------------------------------------------------|:---------------------------------------------------------------|:------------------------------------------------------------|:------------------------------------------------------------|:-----------------------------------------------------------|:---------------------------------------------------------------|:------------------------------------------------------------|:------------------------------------------------------------|:-----------------------------------------------------------|:-------------------------------------------------------------|:--------------------------------------------------------------|:-----------------------------------------------------------|:-----------------------------------------------------------|:------------------------------------------------------|:-------------------------------------------------------|:-----------------------------------------------------------|:-------------------------------------------------------|:-------------------------------------------------------------|:---------------------------------------------------------|:----------------------------------------------------------|:---------------------------------------------------------------|:--------------------------------------------------------------|:-----------------------------------------------------------------|:-------------------------------------------------------------|:------------------------------------------------------|:---------------------------------------------------------|:------------------------------------------------------------|:-------------------------------------------------------|:---------------------------------------------------------------|:----------------------------------------------------------------|:--------------------------------------------------------------------|:---------------------------------------------------------|:----------------------------------------------------|:----------------------------------------------------|:---------------------------------------------------------|:---------------------------------------------------------|:--------------------------------------------------------|:-------------------------------------------------------------|:------------------------------------------------------------|:---------------------------------------------------|:---------------------------------------------------|:--------------------------------------------------|:------------------------------------------------------------|:--------------------------------------------------|:----------------------------------------------------|:---------------------------------------------------|:------------------------------------------------------|:----------------------------------------------|:------------------------------------------------------|:---------------------------------------------------------|:------------------------------------------------------------|:------------------------------------------------------------|:---------------------------------------------------------------|:-------------------------------------------------------------|:-------------------------------------------------------------|:--------------------------------------------------------------|:------------------------------------------------------|:--------------------------------------------------------|:-------------------------------------------------------|:-----------------------------------------------------|:---------------------------------------------------------|:------------------------------------------------------------|:---------------------------------------------------------------|:--------------------------------------------------------------|:-------------------------------------------------------------|:---------------------------------------------------------------------|:-----------------------------------------------------------------------|:------------------------------------------------------------------------|:--------------------------------------------------------------------|:----------------------------------------------------------------|:-------------------------------------------------------------------------|:------------------------------------------------------------------------|:------------------------------------------------|:------------------------------------------------|:---------------------------------------------|:--------------------------------------------------|:-------------------------------------------------|:----------------------------------------------------|:---------------------------------------------|:--------------------------------------------|:--------------------------------------------|:--------------------------------------------|:--------------------------------------------|:------------------------------------------------|:-------------------------------------------------------|:----------------------------------------------------|:-------------------------------------------------|:-----------------------------------------------------|:------------------------------------------------|:------------------------------------------------|:----------------------------------------------------------|:--------------------------------------------------|:-------------------------------------------------|:----------------------------------------------------|:----------------------------------------------------|:----------------------------------------------------|:-----------------------------------------------------|:------------------------------------------------------|:--------------------------------------------------------|:-----------------------------------------------------|:------------------------------------------------------|:----------------------------------------------------------|:----------------------------------------------------------|:-----------------------------------------------------------|:---------------------------------------------------------------|:----------------------------------------------------------------------|:---------------------------------------------------------------------|:-----------------------------------------------------------------|:---------------------------------------------------------------------|:-----------------------------------------------------------|:--------------------------------------------------------|:--------------------------------------------------------|:---------------------------------------------------|:---------------------------------------------------|:--------------------------------------------------------|:------------------------------------------------------------|:--------------------------------------------|:--------------------------------------------|:---------------------------------------------------|:-------------------------------------------------|:----------------------------------------------|:--------------------------------------------------|:---------------------------------------------------|:---------------------------------------------|:------------------------------------------|:---------------------------------------------|:------------------------------------------|:------------------------------------------------|:---------------------------------------------|:------------------------------------------------|:---------------------------------------------|:-----------------------------------------|:------------------------------------------------|:------------------------------------------|:------------------------------------------|:----------------------------------------------|:-----------------------------------------------|:-------------------------------------------------|:--------------------------------------------------|:--------------------------------------------------|:-------------------------------------------------------|:-----------------------------------------------------|:-------------------------------------------------|:----------------------------------------------|:---------------------------------------------------------|:----------------------------------------------------|:-------------------------------------------------------|:-------------------------------------------------------|:---------------------------------------------------------|:----------------------------------------------------|:-------------------------------------------------------|:-------------------------------------------------------|:-------------------------------------------------------|:------------------------------------------------------|:---------------------------------------------------------|:-------------------------------------------------|:---------------------------------------------------------|:------------------------------------------------|:------------------------------------------------|:--------------------------------------------------|:-------------------------------------------------------|:-------------------------------------------------------|:-----------------------------------------------|:-----------------------------------------------|:--------------------------------------------------|:---------------------------------------------------|:----------------------------------------------|:----------------------------------------------|:----------------------------------------------------|:--------------------------------------------------|:----------------------------------------------------|:------------------------------------------------|:------------------------------------------------------|:-------------------------------------------------|:-------------------------------------------|:---------------------------------------------|:-----------------------------------------------|:-----------------------------------------------------|:-------------------------------------------------|:----------------------------------------------------|:-------------------------------------------------|:---------------------------------------------------|:------------------------------------------------|:--------------------------------------------------|:---------------------------------------------------|:-------------------------------------------------|:-------------------------------------------------|:--------------------------------------------------|:------------------------------------------|:--------------------------------------------|:-------------------------------------------|:-----------------------------------------|:---------------------------------------------|:------------------------------------------------|:----------------------------------------------------|:---------------------------------------------------------------|:-------------------------------------------------------------|:------------------------------------------------------|:----------------------------------------------------------|:-------------------------------------------------------|:-------------------------------------------------------|:------------------------------------------------------|:-------------------------------------------------------|:--------------------------------------------------------|:------------------------------------------------------------|:--------------------------------------------------------------|:---------------------------------------------------------|:---------------------------------------------------------|:-----------------------------------------------------------------|:--------------------------------------------------|:---------------------------------------------------------------|:------------------------------------------------------------|:--------------------------------------------------------------|:-----------------------------------------------------------|:-------------------------------------------------------|:---------------------------------------------------------|:---------------------------------------------------------|:----------------------------------------------------|:--------------------------------------------------------|:-----------------------------------------------------|:-----------------------------------------------------|:----------------------------------------------------|:-----------------------------------------------------|:-----------------------------------------------------|:----------------------------------------------------------|:-----------------------------------------------------|:-----------------------------------------------------------|:-------------------------------------------------------|:--------------------------------------------------------|:-------------------------------------------------------------|:------------------------------------------------------------|:---------------------------------------------------------------|:-----------------------------------------------------------|:----------------------------------------------------|:-------------------------------------------------------|:-----------------------------------------------------|:-------------------------------------------------------------|:-------------------------------------------------------|:------------------------------------------------|:------------------------------------------------|:---------------------------------------------|:---------------------------------------------|:-----------------------------------------------|:-----------------------------------------------|:----------------------------------------------|:----------------------------------------------|:--------------------------------------------------|:--------------------------------------------------|:------------------------------------------------------|:------------------------------------------------------|:--------------------------------------------------------|:---------------------------------------------------------|:-------------------------------------------------------|:-----------------------------------------------------|:-----------------------------------------------------|:------------------------------------------------------|:----------------------------------------------|:------------------------------------------------|:-----------------------------------------------|:---------------------------------------------|:-------------------------------------------------|:----------------------------------------------------|:-----------------------------------------------------|:-----------------------------------------------------|:--------------------------------------------------------|:------------------------------------------------------|:----------------------------------------------------------|:--------------------------------------------------------|:------------------------------------------------------|:-----------------------------------------------------|:---------------------------------------------|:----------------------------------------------|:----------------------------------------------------|:----------------------------------------------------|:-----------------------------------------------------|:------------------------------------------------------|:-------------------------------------------------------------|:-------------------------------------------------------------|:----------------------------------------------------|:-----------------------------------------------------------------|:--------------------------------------------------------------|:--------------------------------------------------------------|:-------------------------------------------------------------|:------------------------------------------------------------------|:---------------------------------------------------------------|:---------------------------------------------------------------|:--------------------------------------------------------------|:--------------------------------------------------------|:------------------------------------------------------|:---------------------------------------------------------|:------------------------------------------------------------|:-------------------------------------------------------|:-------------------------------------------------------|:---------------------------------------------------------------|:------------------------------------------------|:-------------------------------------------------------------|:----------------------------------------------------------|:------------------------------------------------------------|:-----------------------------------------------------------|:-----------------------------------------------------|:-------------------------------------------------------|:-------------------------------------------------------|:-------------------------------------------------------|:--------------------------------------------------|:-----------------------------------------------------------|:--------------------------------------------------------|:--------------------------------------------------------|:-------------------------------------------------------|:-----------------------------------------------------------|:--------------------------------------------------------|:--------------------------------------------------------|:-------------------------------------------------------|:------------------------------------------------------|:------------------------------------------------------|:-------------------------------------------------------|:-------------------------------------------------------|:---------------------------------------------------|:-------------------------------------------------------|:---------------------------------------------------|:---------------------------------------------------------|:-----------------------------------------------------|:------------------------------------------------------|:-----------------------------------------------------------|:----------------------------------------------------------|:-------------------------------------------------------------|:---------------------------------------------------------|:--------------------------------------------------|:-----------------------------------------------------|:--------------------------------------------------------|:---------------------------------------------------|:-----------------------------------------------------------|:------------------------------------------------------------|:----------------------------------------------------------------|:-----------------------------------------------------|:--------------------------------------------------|:--------------------------------------------------|:---------------------------------------------------------|:-------------------------------------------------------|:-----------------------------------------------|:-------------------------------------------------------|:--------------------------------------------------------|:------------------------------------------------|:--------------------------------------------------|:-------------------------------------------------|:----------------------------------------------------|:---------------------------------------------------|:---------------------------------------------------------|:-----------------------------------------------------|:-------------------------------------------------------|:--------------------------------------------------------|:------------------------------------------------------|:------------------------------------------------------|:-------------------------------------------------------|:-----------------------------------------------|:-------------------------------------------------|:------------------------------------------------|:----------------------------------------------|:--------------------------------------------------|:-----------------------------------------------------|:---------------------------------------------------------|:-----------|
| postgresql-1-1-1 |      1 | 1/1                                                        | 1/1                                                        | 1/1                                                        | 1/1                                                      | 1/1                                                        | 1/1                                                      | 1/1                                              | 1/1                                               | 1/1                                                   | 1/1                                               | 1/1                                               | 1/1                                                 | 1/1                                                | 1/1                                                   | 1/1                                                  | 1/1                                                        | 1/1                                                  | 1/1                                                       | 1/1                                                 | 1/1                                                      | 1/1                                                       | 1/1                                                     | 1/1                                                     | 1/1                                                      | 1/1                                              | 1/1                                                | 1/1                                               | 1/1                                             | 1/1                                                 | 1/1                                                    | 1/1                                                        | 1/1                                                          | 1/1                                                          | 1/1                                                        | 1/1                                                      | 1/1                                                     | 1/1                                                         | 1/1                                                              | 1/1                                                      | 1/1                                               | 1/1                                                              | 1/1                                                              | 1/1                                                     | 1/1                                                                  | 1/1                                                               | 1/1                                                               | 1/1                                                              | 1/1                                                                   | 1/1                                                                | 1/1                                                                | 1/1                                                               | 1/1                                                            | 1/1                                                             | 1/1                                                          | 1/1                                                          | 1/1                                                       | 1/1                                                          | 1/1                                                             | 1/1                                                           | 1/1                                                        | 1/1                                                                | 1/1                                                 | 1/1                                                              | 1/1                                                           | 1/1                                                             | 1/1                                                          | 1/1                                                      | 1/1                                                        | 1/1                                                        | 1/1                                                        | 1/1                                                            | 1/1                                                         | 1/1                                                         | 1/1                                                        | 1/1                                                            | 1/1                                                         | 1/1                                                         | 1/1                                                        | 1/1                                                          | 1/1                                                           | 1/1                                                        | 1/1                                                        | 1/1                                                   | 1/1                                                    | 1/1                                                        | 1/1                                                    | 1/1                                                          | 1/1                                                      | 1/1                                                       | 1/1                                                            | 1/1                                                           | 1/1                                                              | 1/1                                                          | 1/1                                                   | 1/1                                                      | 1/1                                                         | 1/1                                                    | 1/1                                                            | 1/1                                                             | 1/1                                                                 | 1/1                                                      | 1/1                                                 | 1/1                                                 | 1/1                                                      | 1/1                                                      | 1/1                                                     | 1/1                                                          | 1/1                                                         | 1/1                                                | 1/1                                                | 1/1                                               | 1/1                                                         | 1/1                                               | 1/1                                                 | 1/1                                                | 1/1                                                   | 1/1                                           | 1/1                                                   | 1/1                                                      | 1/1                                                         | 1/1                                                         | 1/1                                                            | 1/1                                                          | 1/1                                                          | 1/1                                                           | 1/1                                                   | 1/1                                                     | 1/1                                                    | 1/1                                                  | 1/1                                                      | 1/1                                                         | 1/1                                                            | 1/1                                                           | 1/1                                                          | 1/1                                                                  | 1/1                                                                    | 1/1                                                                     | 1/1                                                                 | 1/1                                                             | 1/1                                                                      | 1/1                                                                     | 1/1                                             | 1/1                                             | 1/1                                          | 1/1                                               | 1/1                                              | 1/1                                                 | 1/1                                          | 1/1                                         | 1/1                                         | 1/1                                         | 1/1                                         | 1/1                                             | 1/1                                                    | 1/1                                                 | 1/1                                              | 1/1                                                  | 1/1                                             | 1/1                                             | 1/1                                                       | 1/1                                               | 1/1                                              | 1/1                                                 | 1/1                                                 | 1/1                                                 | 1/1                                                  | 1/1                                                   | 1/1                                                     | 1/1                                                  | 1/1                                                   | 1/1                                                       | 1/1                                                       | 1/1                                                        | 1/1                                                            | 1/1                                                                   | 1/1                                                                  | 1/1                                                              | 1/1                                                                  | 1/1                                                        | 1/1                                                     | 1/1                                                     | 1/1                                                | 1/1                                                | 1/1                                                     | 1/1                                                         | 1/1                                         | 1/1                                         | 1/1                                                | 1/1                                              | 1/1                                           | 1/1                                               | 1/1                                                | 1/1                                          | 1/1                                       | 1/1                                          | 1/1                                       | 1/1                                             | 1/1                                          | 1/1                                             | 1/1                                          | 1/1                                      | 1/1                                             | 1/1                                       | 1/1                                       | 1/1                                           | 1/1                                            | 1/1                                              | 1/1                                               | 1/1                                               | 1/1                                                    | 1/1                                                  | 1/1                                              | 1/1                                           | 1/1                                                      | 1/1                                                 | 1/1                                                    | 1/1                                                    | 1/1                                                      | 1/1                                                 | 1/1                                                    | 1/1                                                    | 1/1                                                    | 1/1                                                   | 1/1                                                      | 1/1                                              | 1/1                                                      | 1/1                                             | 1/1                                             | 1/1                                               | 1/1                                                    | 1/1                                                    | 1/1                                            | 1/1                                            | 1/1                                               | 1/1                                                | 1/1                                           | 1/1                                           | 1/1                                                 | 1/1                                               | 1/1                                                 | 1/1                                             | 1/1                                                   | 1/1                                              | 1/1                                        | 1/1                                          | 1/1                                            | 1/1                                                  | 1/1                                              | 1/1                                                 | 1/1                                              | 1/1                                                | 1/1                                             | 1/1                                               | 1/1                                                | 1/1                                              | 1/1                                              | 1/1                                               | 1/1                                       | 1/1                                         | 1/1                                        | 1/1                                      | 1/1                                          | 1/1                                             | 1/1                                                 | 1/1                                                            | 1/1                                                          | 1/1                                                   | 1/1                                                       | 1/1                                                    | 1/1                                                    | 1/1                                                   | 1/1                                                    | 1/1                                                     | 1/1                                                         | 1/1                                                           | 1/1                                                      | 1/1                                                      | 1/1                                                              | 1/1                                               | 1/1                                                            | 1/1                                                         | 1/1                                                           | 1/1                                                        | 1/1                                                    | 1/1                                                      | 1/1                                                      | 1/1                                                 | 1/1                                                     | 1/1                                                  | 1/1                                                  | 1/1                                                 | 1/1                                                  | 1/1                                                  | 1/1                                                       | 1/1                                                  | 1/1                                                        | 1/1                                                    | 1/1                                                     | 1/1                                                          | 1/1                                                         | 1/1                                                            | 1/1                                                        | 1/1                                                 | 1/1                                                    | 1/1                                                  | 1/1                                                          | 1/1                                                    | 1/1                                             | 1/1                                             | 1/1                                          | 1/1                                          | 1/1                                            | 1/1                                            | 1/1                                           | 1/1                                           | 1/1                                               | 1/1                                               | 1/1                                                   | 1/1                                                   | 1/1                                                     | 1/1                                                      | 1/1                                                    | 1/1                                                  | 1/1                                                  | 1/1                                                   | 1/1                                           | 1/1                                             | 1/1                                            | 1/1                                          | 1/1                                              | 1/1                                                 | 1/1                                                  | 1/1                                                  | 1/1                                                     | 1/1                                                   | 1/1                                                       | 1/1                                                     | 1/1                                                   | 1/1                                                  | 1/1                                          | 1/1                                           | 1/1                                                 | 1/1                                                 | 1/1                                                  | 1/1                                                   | 1/1                                                          | 1/1                                                          | 1/1                                                 | 1/1                                                              | 1/1                                                           | 1/1                                                           | 1/1                                                          | 1/1                                                               | 1/1                                                            | 1/1                                                            | 1/1                                                           | 1/1                                                     | 1/1                                                   | 1/1                                                      | 1/1                                                         | 1/1                                                    | 1/1                                                    | 1/1                                                            | 1/1                                             | 1/1                                                          | 1/1                                                       | 1/1                                                         | 1/1                                                        | 1/1                                                  | 1/1                                                    | 1/1                                                    | 1/1                                                    | 1/1                                               | 1/1                                                        | 1/1                                                     | 1/1                                                     | 1/1                                                    | 1/1                                                        | 1/1                                                     | 1/1                                                     | 1/1                                                    | 1/1                                                   | 1/1                                                   | 1/1                                                    | 1/1                                                    | 1/1                                                | 1/1                                                    | 1/1                                                | 1/1                                                      | 1/1                                                  | 1/1                                                   | 1/1                                                        | 1/1                                                       | 1/1                                                          | 1/1                                                      | 1/1                                               | 1/1                                                  | 1/1                                                     | 1/1                                                | 1/1                                                        | 1/1                                                         | 1/1                                                             | 1/1                                                  | 1/1                                               | 1/1                                               | 1/1                                                      | 1/1                                                    | 1/1                                            | 1/1                                                    | 1/1                                                     | 1/1                                             | 1/1                                               | 1/1                                              | 1/1                                                 | 1/1                                                | 1/1                                                      | 1/1                                                  | 1/1                                                    | 1/1                                                     | 1/1                                                   | 1/1                                                   | 1/1                                                    | 1/1                                            | 1/1                                              | 1/1                                             | 1/1                                           | 1/1                                               | 1/1                                                  | 1/1                                                      | yes        |
| postgresql-1-1-2 |      1 | 1/1                                                        | 1/1                                                        | 1/1                                                        | 1/1                                                      | 1/1                                                        | 1/1                                                      | 1/1                                              | 1/1                                               | 1/1                                                   | 1/1                                               | 1/1                                               | 1/1                                                 | 1/1                                                | 1/1                                                   | 1/1                                                  | 1/1                                                        | 1/1                                                  | 1/1                                                       | 1/1                                                 | 1/1                                                      | 1/1                                                       | 1/1                                                     | 1/1                                                     | 1/1                                                      | 1/1                                              | 1/1                                                | 1/1                                               | 1/1                                             | 1/1                                                 | 1/1                                                    | 1/1                                                        | 1/1                                                          | 1/1                                                          | 1/1                                                        | 1/1                                                      | 1/1                                                     | 1/1                                                         | 1/1                                                              | 1/1                                                      | 1/1                                               | 1/1                                                              | 1/1                                                              | 1/1                                                     | 1/1                                                                  | 1/1                                                               | 1/1                                                               | 1/1                                                              | 1/1                                                                   | 1/1                                                                | 1/1                                                                | 1/1                                                               | 1/1                                                            | 1/1                                                             | 1/1                                                          | 1/1                                                          | 1/1                                                       | 1/1                                                          | 1/1                                                             | 1/1                                                           | 1/1                                                        | 1/1                                                                | 1/1                                                 | 1/1                                                              | 1/1                                                           | 1/1                                                             | 1/1                                                          | 1/1                                                      | 1/1                                                        | 1/1                                                        | 1/1                                                        | 1/1                                                            | 1/1                                                         | 1/1                                                         | 1/1                                                        | 1/1                                                            | 1/1                                                         | 1/1                                                         | 1/1                                                        | 1/1                                                          | 1/1                                                           | 1/1                                                        | 1/1                                                        | 1/1                                                   | 1/1                                                    | 1/1                                                        | 1/1                                                    | 1/1                                                          | 1/1                                                      | 1/1                                                       | 1/1                                                            | 1/1                                                           | 1/1                                                              | 1/1                                                          | 1/1                                                   | 1/1                                                      | 1/1                                                         | 1/1                                                    | 1/1                                                            | 1/1                                                             | 1/1                                                                 | 1/1                                                      | 1/1                                                 | 1/1                                                 | 1/1                                                      | 1/1                                                      | 1/1                                                     | 1/1                                                          | 1/1                                                         | 1/1                                                | 1/1                                                | 1/1                                               | 1/1                                                         | 1/1                                               | 1/1                                                 | 1/1                                                | 1/1                                                   | 1/1                                           | 1/1                                                   | 1/1                                                      | 1/1                                                         | 1/1                                                         | 1/1                                                            | 1/1                                                          | 1/1                                                          | 1/1                                                           | 1/1                                                   | 1/1                                                     | 1/1                                                    | 1/1                                                  | 1/1                                                      | 1/1                                                         | 1/1                                                            | 1/1                                                           | 1/1                                                          | 1/1                                                                  | 1/1                                                                    | 1/1                                                                     | 1/1                                                                 | 1/1                                                             | 1/1                                                                      | 1/1                                                                     | 1/1                                             | 1/1                                             | 1/1                                          | 1/1                                               | 1/1                                              | 1/1                                                 | 1/1                                          | 1/1                                         | 1/1                                         | 1/1                                         | 1/1                                         | 1/1                                             | 1/1                                                    | 1/1                                                 | 1/1                                              | 1/1                                                  | 1/1                                             | 1/1                                             | 1/1                                                       | 1/1                                               | 1/1                                              | 1/1                                                 | 1/1                                                 | 1/1                                                 | 1/1                                                  | 1/1                                                   | 1/1                                                     | 1/1                                                  | 1/1                                                   | 1/1                                                       | 1/1                                                       | 1/1                                                        | 1/1                                                            | 1/1                                                                   | 1/1                                                                  | 1/1                                                              | 1/1                                                                  | 1/1                                                        | 1/1                                                     | 1/1                                                     | 1/1                                                | 1/1                                                | 1/1                                                     | 1/1                                                         | 1/1                                         | 1/1                                         | 1/1                                                | 1/1                                              | 1/1                                           | 1/1                                               | 1/1                                                | 1/1                                          | 1/1                                       | 1/1                                          | 1/1                                       | 1/1                                             | 1/1                                          | 1/1                                             | 1/1                                          | 1/1                                      | 1/1                                             | 1/1                                       | 1/1                                       | 1/1                                           | 1/1                                            | 1/1                                              | 1/1                                               | 1/1                                               | 1/1                                                    | 1/1                                                  | 1/1                                              | 1/1                                           | 1/1                                                      | 1/1                                                 | 1/1                                                    | 1/1                                                    | 1/1                                                      | 1/1                                                 | 1/1                                                    | 1/1                                                    | 1/1                                                    | 1/1                                                   | 1/1                                                      | 1/1                                              | 1/1                                                      | 1/1                                             | 1/1                                             | 1/1                                               | 1/1                                                    | 1/1                                                    | 1/1                                            | 1/1                                            | 1/1                                               | 1/1                                                | 1/1                                           | 1/1                                           | 1/1                                                 | 1/1                                               | 1/1                                                 | 1/1                                             | 1/1                                                   | 1/1                                              | 1/1                                        | 1/1                                          | 1/1                                            | 1/1                                                  | 1/1                                              | 1/1                                                 | 1/1                                              | 1/1                                                | 1/1                                             | 1/1                                               | 1/1                                                | 1/1                                              | 1/1                                              | 1/1                                               | 1/1                                       | 1/1                                         | 1/1                                        | 1/1                                      | 1/1                                          | 1/1                                             | 1/1                                                 | 1/1                                                            | 1/1                                                          | 1/1                                                   | 1/1                                                       | 1/1                                                    | 1/1                                                    | 1/1                                                   | 1/1                                                    | 1/1                                                     | 1/1                                                         | 1/1                                                           | 1/1                                                      | 1/1                                                      | 1/1                                                              | 1/1                                               | 1/1                                                            | 1/1                                                         | 1/1                                                           | 1/1                                                        | 1/1                                                    | 1/1                                                      | 1/1                                                      | 1/1                                                 | 1/1                                                     | 1/1                                                  | 1/1                                                  | 1/1                                                 | 1/1                                                  | 1/1                                                  | 1/1                                                       | 1/1                                                  | 1/1                                                        | 1/1                                                    | 1/1                                                     | 1/1                                                          | 1/1                                                         | 1/1                                                            | 1/1                                                        | 1/1                                                 | 1/1                                                    | 1/1                                                  | 1/1                                                          | 1/1                                                    | 1/1                                             | 1/1                                             | 1/1                                          | 1/1                                          | 1/1                                            | 1/1                                            | 1/1                                           | 1/1                                           | 1/1                                               | 1/1                                               | 1/1                                                   | 1/1                                                   | 1/1                                                     | 1/1                                                      | 1/1                                                    | 1/1                                                  | 1/1                                                  | 1/1                                                   | 1/1                                           | 1/1                                             | 1/1                                            | 1/1                                          | 1/1                                              | 1/1                                                 | 1/1                                                  | 1/1                                                  | 1/1                                                     | 1/1                                                   | 1/1                                                       | 1/1                                                     | 1/1                                                   | 1/1                                                  | 1/1                                          | 1/1                                           | 1/1                                                 | 1/1                                                 | 1/1                                                  | 1/1                                                   | 1/1                                                          | 1/1                                                          | 1/1                                                 | 1/1                                                              | 1/1                                                           | 1/1                                                           | 1/1                                                          | 1/1                                                               | 1/1                                                            | 1/1                                                            | 1/1                                                           | 1/1                                                     | 1/1                                                   | 1/1                                                      | 1/1                                                         | 1/1                                                    | 1/1                                                    | 1/1                                                            | 1/1                                             | 1/1                                                          | 1/1                                                       | 1/1                                                         | 1/1                                                        | 1/1                                                  | 1/1                                                    | 1/1                                                    | 1/1                                                    | 1/1                                               | 1/1                                                        | 1/1                                                     | 1/1                                                     | 1/1                                                    | 1/1                                                        | 1/1                                                     | 1/1                                                     | 1/1                                                    | 1/1                                                   | 1/1                                                   | 1/1                                                    | 1/1                                                    | 1/1                                                | 1/1                                                    | 1/1                                                | 1/1                                                      | 1/1                                                  | 1/1                                                   | 1/1                                                        | 1/1                                                       | 1/1                                                          | 1/1                                                      | 1/1                                               | 1/1                                                  | 1/1                                                     | 1/1                                                | 1/1                                                        | 1/1                                                         | 1/1                                                             | 1/1                                                  | 1/1                                               | 1/1                                               | 1/1                                                      | 1/1                                                    | 1/1                                            | 1/1                                                    | 1/1                                                     | 1/1                                             | 1/1                                               | 1/1                                              | 1/1                                                 | 1/1                                                | 1/1                                                      | 1/1                                                  | 1/1                                                    | 1/1                                                     | 1/1                                                   | 1/1                                                   | 1/1                                                    | 1/1                                            | 1/1                                              | 1/1                                             | 1/1                                           | 1/1                                               | 1/1                                                  | 1/1                                                      | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                                                |   postgresql-1-1-1-1-1 |   postgresql-1-1-2-1-1 |
|:-----------------------------------------------------------------------|-----------------------:|-----------------------:|
| statistics_tab about call_center.cc_call_center_sk - all               |                 136.72 |                 100.25 |
| statistics_tab about call_center.cc_call_center_id - all               |                   4.70 |                   2.94 |
| statistics_tab about call_center.cc_rec_start_date - all               |                   1.48 |                   2.62 |
| statistics_tab about call_center.cc_rec_end_date - all                 |                   1.09 |                   1.93 |
| statistics_tab about call_center.cc_closed_date_sk - all               |                   0.78 |                   1.78 |
| statistics_tab about call_center.cc_open_date_sk - all                 |                   0.88 |                   1.55 |
| statistics_tab about call_center.cc_name - all                         |                   1.11 |                   2.49 |
| statistics_tab about call_center.cc_class - all                        |                   1.24 |                   2.27 |
| statistics_tab about call_center.cc_employees - all                    |                   0.96 |                   1.44 |
| statistics_tab about call_center.cc_sq_ft - all                        |                   0.81 |                   1.70 |
| statistics_tab about call_center.cc_hours - all                        |                   1.19 |                   1.89 |
| statistics_tab about call_center.cc_manager - all                      |                   0.87 |                   1.71 |
| statistics_tab about call_center.cc_mkt_id - all                       |                   0.88 |                   1.87 |
| statistics_tab about call_center.cc_mkt_class - all                    |                   0.89 |                   2.14 |
| statistics_tab about call_center.cc_mkt_desc - all                     |                   1.67 |                   2.48 |
| statistics_tab about call_center.cc_market_manager - all               |                   0.94 |                   1.99 |
| statistics_tab about call_center.cc_division - all                     |                   0.69 |                   1.51 |
| statistics_tab about call_center.cc_division_name - all                |                   0.84 |                   1.99 |
| statistics_tab about call_center.cc_company - all                      |                   0.71 |                   1.57 |
| statistics_tab about call_center.cc_company_name - all                 |                   1.11 |                   1.94 |
| statistics_tab about call_center.cc_street_number - all                |                   1.54 |                   1.76 |
| statistics_tab about call_center.cc_street_name - all                  |                   1.21 |                   1.89 |
| statistics_tab about call_center.cc_street_type - all                  |                   1.22 |                   1.80 |
| statistics_tab about call_center.cc_suite_number - all                 |                   1.05 |                   1.68 |
| statistics_tab about call_center.cc_city - all                         |                   0.90 |                   1.53 |
| statistics_tab about call_center.cc_county - all                       |                   1.22 |                   1.68 |
| statistics_tab about call_center.cc_state - all                        |                   0.98 |                   1.63 |
| statistics_tab about call_center.cc_zip - all                          |                   1.01 |                   1.67 |
| statistics_tab about call_center.cc_country - all                      |                   0.99 |                   1.67 |
| statistics_tab about call_center.cc_gmt_offset - all                   |                   2.22 |                   2.37 |
| statistics_tab about call_center.cc_tax_percentage - all               |                   1.28 |                   2.01 |
| statistics_tab about catalog_page.cp_catalog_page_sk - all             |                  19.23 |                   5.38 |
| statistics_tab about catalog_page.cp_catalog_page_id - all             |                  18.03 |                  13.34 |
| statistics_tab about catalog_page.cp_start_date_sk - all               |                   2.82 |                   3.40 |
| statistics_tab about catalog_page.cp_end_date_sk - all                 |                   2.63 |                   3.56 |
| statistics_tab about catalog_page.cp_department - all                  |                   3.67 |                   4.91 |
| statistics_tab about catalog_page.cp_catalog_number - all              |                   2.80 |                   4.89 |
| statistics_tab about catalog_page.cp_catalog_page_number - all         |                   2.82 |                   4.72 |
| statistics_tab about catalog_page.cp_description - all                 |                  15.23 |                  17.83 |
| statistics_tab about catalog_page.cp_type - all                        |                   4.12 |                   5.14 |
| statistics_tab about catalog_returns.cr_returned_date_sk - all         |               10178.38 |                 712.18 |
| statistics_tab about catalog_returns.cr_returned_time_sk - all         |                 320.69 |                 313.99 |
| statistics_tab about catalog_returns.cr_item_sk - all                  |                 709.79 |                 820.12 |
| statistics_tab about catalog_returns.cr_refunded_customer_sk - all     |                 304.82 |                 313.74 |
| statistics_tab about catalog_returns.cr_refunded_cdemo_sk - all        |                 303.95 |                 312.74 |
| statistics_tab about catalog_returns.cr_refunded_hdemo_sk - all        |                 254.29 |                 671.38 |
| statistics_tab about catalog_returns.cr_refunded_addr_sk - all         |                 399.60 |                 510.04 |
| statistics_tab about catalog_returns.cr_returning_customer_sk - all    |                 907.96 |                 939.36 |
| statistics_tab about catalog_returns.cr_returning_cdemo_sk - all       |                 317.43 |                 321.29 |
| statistics_tab about catalog_returns.cr_returning_hdemo_sk - all       |                 270.14 |                 268.68 |
| statistics_tab about catalog_returns.cr_returning_addr_sk - all        |                 304.01 |                 309.01 |
| statistics_tab about catalog_returns.cr_call_center_sk - all           |                 263.61 |                 274.71 |
| statistics_tab about catalog_returns.cr_catalog_page_sk - all          |                 251.15 |                 258.78 |
| statistics_tab about catalog_returns.cr_ship_mode_sk - all             |                 256.47 |                 259.01 |
| statistics_tab about catalog_returns.cr_warehouse_sk - all             |                 462.83 |                 568.89 |
| statistics_tab about catalog_returns.cr_reason_sk - all                |                 282.84 |                 274.39 |
| statistics_tab about catalog_returns.cr_order_number - all             |                 447.30 |                 323.91 |
| statistics_tab about catalog_returns.cr_return_quantity - all          |                 286.42 |                 382.02 |
| statistics_tab about catalog_returns.cr_return_amount - all            |                 510.15 |                 625.17 |
| statistics_tab about catalog_returns.cr_return_tax - all               |                 441.94 |                 461.86 |
| statistics_tab about catalog_returns.cr_return_amt_inc_tax - all       |                 491.57 |                 528.25 |
| statistics_tab about catalog_returns.cr_fee - all                      |                 599.16 |                 478.30 |
| statistics_tab about catalog_returns.cr_return_ship_cost - all         |                 474.22 |                 483.93 |
| statistics_tab about catalog_returns.cr_refunded_cash - all            |                 470.54 |                 486.15 |
| statistics_tab about catalog_returns.cr_reversed_charge - all          |                 460.68 |                 994.58 |
| statistics_tab about catalog_returns.cr_store_credit - all             |                 477.19 |                 583.74 |
| statistics_tab about catalog_returns.cr_net_loss - all                 |                 492.65 |                 494.37 |
| statistics_tab about catalog_sales.cs_sold_date_sk - all               |               36432.95 |                3747.42 |
| statistics_tab about catalog_sales.cs_sold_time_sk - all               |                2208.54 |                2318.13 |
| statistics_tab about catalog_sales.cs_ship_date_sk - all               |                2427.29 |                2586.15 |
| statistics_tab about catalog_sales.cs_bill_customer_sk - all           |                3986.41 |                6840.04 |
| statistics_tab about catalog_sales.cs_bill_cdemo_sk - all              |                2365.73 |                2488.60 |
| statistics_tab about catalog_sales.cs_bill_hdemo_sk - all              |                2107.55 |                2334.41 |
| statistics_tab about catalog_sales.cs_bill_addr_sk - all               |                2444.06 |                3202.96 |
| statistics_tab about catalog_sales.cs_ship_customer_sk - all           |                3983.94 |                5452.52 |
| statistics_tab about catalog_sales.cs_ship_cdemo_sk - all              |                2337.96 |                2843.35 |
| statistics_tab about catalog_sales.cs_ship_hdemo_sk - all              |                2114.52 |                2433.03 |
| statistics_tab about catalog_sales.cs_ship_addr_sk - all               |                3923.97 |                5549.34 |
| statistics_tab about catalog_sales.cs_call_center_sk - all             |                3523.59 |                5274.88 |
| statistics_tab about catalog_sales.cs_catalog_page_sk - all            |                2546.09 |                3454.64 |
| statistics_tab about catalog_sales.cs_ship_mode_sk - all               |                2155.22 |                2820.20 |
| statistics_tab about catalog_sales.cs_warehouse_sk - all               |                4963.48 |                7506.60 |
| statistics_tab about catalog_sales.cs_item_sk - all                    |                8485.03 |               13284.77 |
| statistics_tab about catalog_sales.cs_promo_sk - all                   |                8369.34 |               13970.90 |
| statistics_tab about catalog_sales.cs_order_number - all               |                4788.89 |                4973.31 |
| statistics_tab about catalog_sales.cs_quantity - all                   |                2454.35 |                3146.34 |
| statistics_tab about catalog_sales.cs_wholesale_cost - all             |                4209.84 |                4526.68 |
| statistics_tab about catalog_sales.cs_list_price - all                 |                4457.53 |                4908.60 |
| statistics_tab about catalog_sales.cs_sales_price - all                |                4176.22 |                4740.07 |
| statistics_tab about catalog_sales.cs_ext_discount_amt - all           |                4823.57 |                5059.64 |
| statistics_tab about catalog_sales.cs_ext_sales_price - all            |                5111.89 |                4750.20 |
| statistics_tab about catalog_sales.cs_ext_wholesale_cost - all         |                4662.73 |                4846.28 |
| statistics_tab about catalog_sales.cs_ext_list_price - all             |                5602.06 |                5751.39 |
| statistics_tab about catalog_sales.cs_ext_tax - all                    |                4208.85 |                4819.02 |
| statistics_tab about catalog_sales.cs_coupon_amt - all                 |                3657.43 |                3979.74 |
| statistics_tab about catalog_sales.cs_ext_ship_cost - all              |                4682.12 |                5190.81 |
| statistics_tab about catalog_sales.cs_net_paid - all                   |                4711.89 |                4858.53 |
| statistics_tab about catalog_sales.cs_net_paid_inc_tax - all           |                4741.52 |                4874.33 |
| statistics_tab about catalog_sales.cs_net_paid_inc_ship - all          |                5283.37 |                5192.95 |
| statistics_tab about catalog_sales.cs_net_paid_inc_ship_tax - all      |                5333.75 |                5779.72 |
| statistics_tab about catalog_sales.cs_net_profit - all                 |                4898.07 |                4827.25 |
| statistics_tab about customer.c_customer_sk - all                      |                 605.83 |                 134.75 |
| statistics_tab about customer.c_customer_id - all                      |                 619.41 |                 639.23 |
| statistics_tab about customer.c_current_cdemo_sk - all                 |                 273.59 |                 281.39 |
| statistics_tab about customer.c_current_hdemo_sk - all                 |                 106.68 |                 112.83 |
| statistics_tab about customer.c_current_addr_sk - all                  |                 251.73 |                 264.48 |
| statistics_tab about customer.c_first_shipto_date_sk - all             |                 104.82 |                 106.21 |
| statistics_tab about customer.c_first_sales_date_sk - all              |                 106.16 |                 105.17 |
| statistics_tab about customer.c_salutation - all                       |                 126.57 |                 123.74 |
| statistics_tab about customer.c_first_name - all                       |                 189.08 |                 177.61 |
| statistics_tab about customer.c_last_name - all                        |                 214.69 |                 197.54 |
| statistics_tab about customer.c_preferred_cust_flag - all              |                 119.87 |                 116.97 |
| statistics_tab about customer.c_birth_day - all                        |                  98.41 |                  95.97 |
| statistics_tab about customer.c_birth_month - all                      |                  95.77 |                  93.30 |
| statistics_tab about customer.c_birth_year - all                       |                 100.17 |                  99.07 |
| statistics_tab about customer.c_birth_country - all                    |                 217.06 |                 217.87 |
| statistics_tab about customer.c_login - all                            |                  83.92 |                  96.47 |
| statistics_tab about customer.c_email_address - all                    |                 755.34 |                 734.43 |
| statistics_tab about customer.c_last_review_date - all                 |                 185.31 |                 214.45 |
| statistics_tab about customer_address.ca_address_sk - all              |                 250.51 |                  64.86 |
| statistics_tab about customer_address.ca_address_id - all              |                 277.17 |                 699.63 |
| statistics_tab about customer_address.ca_street_number - all           |                  76.56 |                 237.74 |
| statistics_tab about customer_address.ca_street_name - all             |                  79.09 |                 213.38 |
| statistics_tab about customer_address.ca_street_type - all             |                  66.20 |                  82.16 |
| statistics_tab about customer_address.ca_suite_number - all            |                  64.42 |                  67.79 |
| statistics_tab about customer_address.ca_city - all                    |                  66.64 |                  68.56 |
| statistics_tab about customer_address.ca_county - all                  |                  91.52 |                  93.95 |
| statistics_tab about customer_address.ca_state - all                   |                  60.28 |                  64.48 |
| statistics_tab about customer_address.ca_zip - all                     |                  84.15 |                  75.38 |
| statistics_tab about customer_address.ca_country - all                 |                  57.67 |                  57.77 |
| statistics_tab about customer_address.ca_gmt_offset - all              |                  57.49 |                  57.43 |
| statistics_tab about customer_address.ca_location_type - all           |                  74.88 |                  71.49 |
| statistics_tab about customer_demographics.cd_demo_sk - all            |                1852.55 |                 439.93 |
| statistics_tab about customer_demographics.cd_gender - all             |                 304.98 |                 326.75 |
| statistics_tab about customer_demographics.cd_marital_status - all     |                 432.16 |                 341.78 |
| statistics_tab about customer_demographics.cd_education_status - all   |                 437.52 |                 427.74 |
| statistics_tab about customer_demographics.cd_purchase_estimate - all  |                 311.48 |                 305.40 |
| statistics_tab about customer_demographics.cd_credit_rating - all      |                 398.66 |                 366.04 |
| statistics_tab about customer_demographics.cd_dep_count - all          |                 313.99 |                 296.10 |
| statistics_tab about customer_demographics.cd_dep_employed_count - all |                 296.82 |                 287.58 |
| statistics_tab about customer_demographics.cd_dep_college_count - all  |                 300.91 |                 293.39 |
| statistics_tab about date_dim.d_date_sk - all                          |                  70.26 |                  18.99 |
| statistics_tab about date_dim.d_date_id - all                          |                  73.90 |                  68.68 |
| statistics_tab about date_dim.d_date - all                             |                  42.60 |                  40.26 |
| statistics_tab about date_dim.d_month_seq - all                        |                  10.84 |                  10.77 |
| statistics_tab about date_dim.d_week_seq - all                         |                  11.26 |                  10.79 |
| statistics_tab about date_dim.d_quarter_seq - all                      |                  10.96 |                  10.52 |
| statistics_tab about date_dim.d_year - all                             |                  16.31 |                  13.64 |
| statistics_tab about date_dim.d_dow - all                              |                  11.87 |                  11.22 |
| statistics_tab about date_dim.d_moy - all                              |                  12.13 |                  11.24 |
| statistics_tab about date_dim.d_dom - all                              |                  12.76 |                  11.63 |
| statistics_tab about date_dim.d_qoy - all                              |                  11.83 |                  15.21 |
| statistics_tab about date_dim.d_fy_year - all                          |                  11.44 |                  11.53 |
| statistics_tab about date_dim.d_fy_quarter_seq - all                   |                  11.59 |                  11.41 |
| statistics_tab about date_dim.d_fy_week_seq - all                      |                  11.66 |                  11.60 |
| statistics_tab about date_dim.d_day_name - all                         |                  19.56 |                  18.52 |
| statistics_tab about date_dim.d_quarter_name - all                     |                  18.15 |                  18.18 |
| statistics_tab about date_dim.d_holiday - all                          |                  18.36 |                  17.63 |
| statistics_tab about date_dim.d_weekend - all                          |                  18.63 |                  18.13 |
| statistics_tab about date_dim.d_following_holiday - all                |                  19.61 |                  18.81 |
| statistics_tab about date_dim.d_first_dom - all                        |                  12.96 |                  12.42 |
| statistics_tab about date_dim.d_last_dom - all                         |                  14.75 |                  13.79 |
| statistics_tab about date_dim.d_same_day_ly - all                      |                  13.59 |                  12.80 |
| statistics_tab about date_dim.d_same_day_lq - all                      |                  14.77 |                  12.82 |
| statistics_tab about date_dim.d_current_day - all                      |                  21.69 |                  19.77 |
| statistics_tab about date_dim.d_current_week - all                     |                  21.63 |                  20.17 |
| statistics_tab about date_dim.d_current_month - all                    |                  24.82 |                  21.09 |
| statistics_tab about date_dim.d_current_quarter - all                  |                  22.23 |                  21.14 |
| statistics_tab about date_dim.d_current_year - all                     |                  22.08 |                  21.52 |
| statistics_tab about dbgen_version.dv_version - all                    |                   3.36 |                   1.59 |
| statistics_tab about dbgen_version.dv_create_date - all                |                   1.73 |                   1.38 |
| statistics_tab about dbgen_version.dv_create_time - all                |                   1.98 |                   1.60 |
| statistics_tab about dbgen_version.dv_cmdline_args - all               |                   1.38 |                   1.25 |
| statistics_tab about household_demographics.hd_demo_sk - all           |                  10.94 |                   3.10 |
| statistics_tab about household_demographics.hd_income_band_sk - all    |                   2.30 |                   2.30 |
| statistics_tab about household_demographics.hd_buy_potential - all     |                   2.68 |                   2.96 |
| statistics_tab about household_demographics.hd_dep_count - all         |                   2.28 |                   2.32 |
| statistics_tab about household_demographics.hd_vehicle_count - all     |                   2.59 |                   2.31 |
| statistics_tab about income_band.ib_income_band_sk - all               |                   4.04 |                   1.34 |
| statistics_tab about income_band.ib_lower_bound - all                  |                   1.18 |                   1.40 |
| statistics_tab about income_band.ib_upper_bound - all                  |                   1.51 |                   1.27 |
| statistics_tab about inventory.inv_date_sk - all                       |              110434.49 |               23298.18 |
| statistics_tab about inventory.inv_item_sk - all                       |               53371.52 |               63415.83 |
| statistics_tab about inventory.inv_warehouse_sk - all                  |               22117.51 |               20499.46 |
| statistics_tab about inventory.inv_quantity_on_hand - all              |               23059.24 |               24595.57 |
| statistics_tab about item.i_item_sk - all                              |                 288.44 |                  49.85 |
| statistics_tab about item.i_item_id - all                              |                  98.36 |                  94.03 |
| statistics_tab about item.i_rec_start_date - all                       |                  31.39 |                  35.64 |
| statistics_tab about item.i_rec_end_date - all                         |                  28.73 |                  28.50 |
| statistics_tab about item.i_item_desc - all                            |                 122.05 |                 127.46 |
| statistics_tab about item.i_current_price - all                        |                  36.72 |                  39.89 |
| statistics_tab about item.i_wholesale_cost - all                       |                  34.82 |                  36.65 |
| statistics_tab about item.i_brand_id - all                             |                  24.03 |                  29.04 |
| statistics_tab about item.i_brand - all                                |                  84.67 |                  91.90 |
| statistics_tab about item.i_class_id - all                             |                  23.60 |                  22.81 |
| statistics_tab about item.i_class - all                                |                  58.80 |                  57.39 |
| statistics_tab about item.i_category_id - all                          |                  22.78 |                  23.15 |
| statistics_tab about item.i_category - all                             |                  52.64 |                  52.32 |
| statistics_tab about item.i_manufact_id - all                          |                  25.07 |                  24.56 |
| statistics_tab about item.i_manufact - all                             |                  65.10 |                  62.19 |
| statistics_tab about item.i_size - all                                 |                  43.03 |                  43.34 |
| statistics_tab about item.i_formulation - all                          |                  89.05 |                  86.93 |
| statistics_tab about item.i_color - all                                |                  48.96 |                  47.81 |
| statistics_tab about item.i_units - all                                |                  52.06 |                  44.03 |
| statistics_tab about item.i_container - all                            |                  43.03 |                  38.53 |
| statistics_tab about item.i_manager_id - all                           |                  25.52 |                  24.78 |
| statistics_tab about item.i_product_name - all                         |                 207.31 |                 193.38 |
| statistics_tab about promotion.p_promo_sk - all                        |                   5.91 |                   1.66 |
| statistics_tab about promotion.p_promo_id - all                        |                   1.44 |                   2.01 |
| statistics_tab about promotion.p_start_date_sk - all                   |                   1.05 |                   1.42 |
| statistics_tab about promotion.p_end_date_sk - all                     |                   1.17 |                   1.47 |
| statistics_tab about promotion.p_item_sk - all                         |                   1.20 |                   1.34 |
| statistics_tab about promotion.p_cost - all                            |                   1.44 |                   1.36 |
| statistics_tab about promotion.p_response_target - all                 |                   1.09 |                   1.21 |
| statistics_tab about promotion.p_promo_name - all                      |                   1.42 |                   1.72 |
| statistics_tab about promotion.p_channel_dmail - all                   |                   1.14 |                   1.68 |
| statistics_tab about promotion.p_channel_email - all                   |                   1.68 |                   1.38 |
| statistics_tab about promotion.p_channel_catalog - all                 |                   1.70 |                   1.92 |
| statistics_tab about promotion.p_channel_tv - all                      |                   2.16 |                   1.67 |
| statistics_tab about promotion.p_channel_radio - all                   |                   1.53 |                   1.42 |
| statistics_tab about promotion.p_channel_press - all                   |                   1.49 |                   1.39 |
| statistics_tab about promotion.p_channel_event - all                   |                   1.68 |                   1.37 |
| statistics_tab about promotion.p_channel_demo - all                    |                   2.41 |                   1.39 |
| statistics_tab about promotion.p_channel_details - all                 |                   2.11 |                   1.68 |
| statistics_tab about promotion.p_purpose - all                         |                   1.32 |                   1.42 |
| statistics_tab about promotion.p_discount_active - all                 |                   1.19 |                   1.47 |
| statistics_tab about reason.r_reason_sk - all                          |                   3.38 |                   1.64 |
| statistics_tab about reason.r_reason_id - all                          |                   1.08 |                   1.20 |
| statistics_tab about reason.r_reason_desc - all                        |                   0.96 |                   1.48 |
| statistics_tab about ship_mode.sm_ship_mode_sk - all                   |                   3.50 |                   1.19 |
| statistics_tab about ship_mode.sm_ship_mode_id - all                   |                   0.99 |                   1.17 |
| statistics_tab about ship_mode.sm_type - all                           |                   0.80 |                   1.15 |
| statistics_tab about ship_mode.sm_code - all                           |                   0.93 |                   1.13 |
| statistics_tab about ship_mode.sm_carrier - all                        |                   0.79 |                   1.42 |
| statistics_tab about ship_mode.sm_contract - all                       |                   0.77 |                   1.18 |
| statistics_tab about store.s_store_sk - all                            |                   2.99 |                   1.44 |
| statistics_tab about store.s_store_id - all                            |                   1.05 |                   1.23 |
| statistics_tab about store.s_rec_start_date - all                      |                   1.00 |                   1.50 |
| statistics_tab about store.s_rec_end_date - all                        |                   0.93 |                   1.12 |
| statistics_tab about store.s_closed_date_sk - all                      |                   0.92 |                   1.02 |
| statistics_tab about store.s_store_name - all                          |                   1.27 |                   1.50 |
| statistics_tab about store.s_number_employees - all                    |                   0.99 |                   1.06 |
| statistics_tab about store.s_floor_space - all                         |                   2.02 |                   1.25 |
| statistics_tab about store.s_hours - all                               |                   1.25 |                   1.45 |
| statistics_tab about store.s_manager - all                             |                   0.99 |                   1.24 |
| statistics_tab about store.s_market_id - all                           |                   1.00 |                   1.59 |
| statistics_tab about store.s_geography_class - all                     |                   1.10 |                   1.30 |
| statistics_tab about store.s_market_desc - all                         |                   1.27 |                   1.50 |
| statistics_tab about store.s_market_manager - all                      |                   1.10 |                   1.27 |
| statistics_tab about store.s_division_id - all                         |                   1.90 |                   1.31 |
| statistics_tab about store.s_division_name - all                       |                   1.35 |                   1.07 |
| statistics_tab about store.s_company_id - all                          |                   1.50 |                   1.45 |
| statistics_tab about store.s_company_name - all                        |                   1.61 |                   1.45 |
| statistics_tab about store.s_street_number - all                       |                   2.07 |                   1.48 |
| statistics_tab about store.s_street_name - all                         |                   2.87 |                   1.53 |
| statistics_tab about store.s_street_type - all                         |                   1.75 |                   1.33 |
| statistics_tab about store.s_suite_number - all                        |                   2.36 |                   1.56 |
| statistics_tab about store.s_city - all                                |                   1.59 |                   1.40 |
| statistics_tab about store.s_county - all                              |                   1.54 |                   1.27 |
| statistics_tab about store.s_state - all                               |                   1.70 |                   1.50 |
| statistics_tab about store.s_zip - all                                 |                   1.36 |                   1.47 |
| statistics_tab about store.s_country - all                             |                   1.58 |                   1.38 |
| statistics_tab about store.s_gmt_offset - all                          |                   1.88 |                   1.34 |
| statistics_tab about store.s_tax_precentage - all                      |                   1.54 |                   1.63 |
| statistics_tab about store_returns.sr_returned_date_sk - all           |               22567.09 |                1792.52 |
| statistics_tab about store_returns.sr_return_time_sk - all             |                 507.57 |                 523.34 |
| statistics_tab about store_returns.sr_item_sk - all                    |                1880.05 |                2264.21 |
| statistics_tab about store_returns.sr_customer_sk - all                |                1412.22 |                1632.21 |
| statistics_tab about store_returns.sr_cdemo_sk - all                   |                 596.64 |                 603.07 |
| statistics_tab about store_returns.sr_hdemo_sk - all                   |                 490.87 |                 620.93 |
| statistics_tab about store_returns.sr_addr_sk - all                    |                 557.18 |                 807.62 |
| statistics_tab about store_returns.sr_store_sk - all                   |                1281.47 |                1557.03 |
| statistics_tab about store_returns.sr_reason_sk - all                  |                 507.15 |                 497.45 |
| statistics_tab about store_returns.sr_ticket_number - all              |                 800.81 |                 622.38 |
| statistics_tab about store_returns.sr_return_quantity - all            |                 510.49 |                 520.12 |
| statistics_tab about store_returns.sr_return_amt - all                 |                 885.64 |                 945.17 |
| statistics_tab about store_returns.sr_return_tax - all                 |                 833.18 |                 839.87 |
| statistics_tab about store_returns.sr_return_amt_inc_tax - all         |                1036.98 |                 921.25 |
| statistics_tab about store_returns.sr_fee - all                        |                 859.34 |                 861.62 |
| statistics_tab about store_returns.sr_return_ship_cost - all           |                1092.11 |                 903.25 |
| statistics_tab about store_returns.sr_refunded_cash - all              |                 877.00 |                 925.39 |
| statistics_tab about store_returns.sr_reversed_charge - all            |                 857.00 |                 910.62 |
| statistics_tab about store_returns.sr_store_credit - all               |                 851.56 |                 891.90 |
| statistics_tab about store_returns.sr_net_loss - all                   |                 925.65 |                 992.53 |
| statistics_tab about store_sales.ss_sold_date_sk - all                 |              203079.30 |               10492.65 |
| statistics_tab about store_sales.ss_sold_time_sk - all                 |                4395.64 |                4467.43 |
| statistics_tab about store_sales.ss_item_sk - all                      |               21104.23 |               27089.92 |
| statistics_tab about store_sales.ss_customer_sk - all                  |                7754.69 |               10606.01 |
| statistics_tab about store_sales.ss_cdemo_sk - all                     |                4552.99 |                4809.17 |
| statistics_tab about store_sales.ss_hdemo_sk - all                     |                4795.13 |                5082.89 |
| statistics_tab about store_sales.ss_addr_sk - all                      |                4464.90 |                5976.03 |
| statistics_tab about store_sales.ss_store_sk - all                     |                7500.36 |                9814.13 |
| statistics_tab about store_sales.ss_promo_sk - all                     |               20114.18 |               29350.07 |
| statistics_tab about store_sales.ss_ticket_number - all                |                5149.04 |                5744.12 |
| statistics_tab about store_sales.ss_quantity - all                     |                4708.72 |                5825.11 |
| statistics_tab about store_sales.ss_wholesale_cost - all               |                8648.67 |                9564.54 |
| statistics_tab about store_sales.ss_list_price - all                   |                8547.51 |               10298.30 |
| statistics_tab about store_sales.ss_sales_price - all                  |                8625.61 |                8707.81 |
| statistics_tab about store_sales.ss_ext_discount_amt - all             |                7144.39 |                7767.67 |
| statistics_tab about store_sales.ss_ext_sales_price - all              |                9574.91 |               10313.20 |
| statistics_tab about store_sales.ss_ext_wholesale_cost - all           |                9330.22 |               10027.16 |
| statistics_tab about store_sales.ss_ext_list_price - all               |               10413.19 |               11702.77 |
| statistics_tab about store_sales.ss_ext_tax - all                      |                8971.85 |                8986.60 |
| statistics_tab about store_sales.ss_coupon_amt - all                   |                7011.49 |                7835.63 |
| statistics_tab about store_sales.ss_net_paid - all                     |                9415.89 |               10725.80 |
| statistics_tab about store_sales.ss_net_paid_inc_tax - all             |                9558.05 |                9823.82 |
| statistics_tab about store_sales.ss_net_profit - all                   |                9914.46 |                9491.75 |
| statistics_tab about time_dim.t_time_sk - all                          |                  78.17 |                  21.79 |
| statistics_tab about time_dim.t_time_id - all                          |                  87.30 |                  89.25 |
| statistics_tab about time_dim.t_time - all                             |                  14.38 |                  13.66 |
| statistics_tab about time_dim.t_hour - all                             |                  14.21 |                  13.02 |
| statistics_tab about time_dim.t_minute - all                           |                  13.68 |                  13.58 |
| statistics_tab about time_dim.t_second - all                           |                  14.86 |                  14.43 |
| statistics_tab about time_dim.t_am_pm - all                            |                  31.31 |                  30.30 |
| statistics_tab about time_dim.t_shift - all                            |                  33.50 |                  29.16 |
| statistics_tab about time_dim.t_sub_shift - all                        |                  35.65 |                  33.45 |
| statistics_tab about time_dim.t_meal_time - all                        |                  27.67 |                  26.88 |
| statistics_tab about warehouse.w_warehouse_sk - all                    |                   3.67 |                   1.44 |
| statistics_tab about warehouse.w_warehouse_id - all                    |                   1.71 |                   1.46 |
| statistics_tab about warehouse.w_warehouse_name - all                  |                   1.65 |                   1.28 |
| statistics_tab about warehouse.w_warehouse_sq_ft - all                 |                   1.58 |                   1.09 |
| statistics_tab about warehouse.w_street_number - all                   |                   1.94 |                   1.22 |
| statistics_tab about warehouse.w_street_name - all                     |                   1.49 |                   1.32 |
| statistics_tab about warehouse.w_street_type - all                     |                   1.62 |                   1.64 |
| statistics_tab about warehouse.w_suite_number - all                    |                   1.38 |                   1.34 |
| statistics_tab about warehouse.w_city - all                            |                   1.63 |                   1.16 |
| statistics_tab about warehouse.w_county - all                          |                   1.34 |                   1.27 |
| statistics_tab about warehouse.w_state - all                           |                   1.55 |                   1.31 |
| statistics_tab about warehouse.w_zip - all                             |                   1.45 |                   1.11 |
| statistics_tab about warehouse.w_country - all                         |                   1.63 |                   1.24 |
| statistics_tab about warehouse.w_gmt_offset - all                      |                   1.45 |                   1.08 |
| statistics_tab about web_page.wp_web_page_sk - all                     |                   4.54 |                   1.36 |
| statistics_tab about web_page.wp_web_page_id - all                     |                   1.78 |                   1.61 |
| statistics_tab about web_page.wp_rec_start_date - all                  |                   1.91 |                   1.59 |
| statistics_tab about web_page.wp_rec_end_date - all                    |                   1.64 |                   1.47 |
| statistics_tab about web_page.wp_creation_date_sk - all                |                   1.40 |                   1.16 |
| statistics_tab about web_page.wp_access_date_sk - all                  |                   1.50 |                   1.27 |
| statistics_tab about web_page.wp_autogen_flag - all                    |                   1.41 |                   1.54 |
| statistics_tab about web_page.wp_customer_sk - all                     |                   1.11 |                   1.27 |
| statistics_tab about web_page.wp_url - all                             |                   1.43 |                   1.48 |
| statistics_tab about web_page.wp_type - all                            |                   1.32 |                   1.28 |
| statistics_tab about web_page.wp_char_count - all                      |                   1.56 |                   1.26 |
| statistics_tab about web_page.wp_link_count - all                      |                   1.53 |                   1.23 |
| statistics_tab about web_page.wp_image_count - all                     |                   2.03 |                   1.22 |
| statistics_tab about web_page.wp_max_ad_count - all                    |                   1.39 |                   1.21 |
| statistics_tab about web_returns.wr_returned_date_sk - all             |                5934.95 |                 395.38 |
| statistics_tab about web_returns.wr_returned_time_sk - all             |                 160.07 |                 161.92 |
| statistics_tab about web_returns.wr_item_sk - all                      |                 348.37 |                 365.26 |
| statistics_tab about web_returns.wr_refunded_customer_sk - all         |                 203.14 |                 173.93 |
| statistics_tab about web_returns.wr_refunded_cdemo_sk - all            |                 237.49 |                 168.20 |
| statistics_tab about web_returns.wr_refunded_hdemo_sk - all            |                 143.06 |                 146.90 |
| statistics_tab about web_returns.wr_refunded_addr_sk - all             |                 171.31 |                 168.37 |
| statistics_tab about web_returns.wr_returning_customer_sk - all        |                 368.07 |                 369.36 |
| statistics_tab about web_returns.wr_returning_cdemo_sk - all           |                 169.78 |                 172.85 |
| statistics_tab about web_returns.wr_returning_hdemo_sk - all           |                 139.84 |                 148.90 |
| statistics_tab about web_returns.wr_returning_addr_sk - all            |                 163.00 |                 172.74 |
| statistics_tab about web_returns.wr_web_page_sk - all                  |                 127.41 |                 135.47 |
| statistics_tab about web_returns.wr_reason_sk - all                    |                 134.28 |                 137.54 |
| statistics_tab about web_returns.wr_order_number - all                 |                 208.87 |                 154.84 |
| statistics_tab about web_returns.wr_return_quantity - all              |                 138.25 |                 135.81 |
| statistics_tab about web_returns.wr_return_amt - all                   |                 251.51 |                 261.41 |
| statistics_tab about web_returns.wr_return_tax - all                   |                 231.20 |                 232.71 |
| statistics_tab about web_returns.wr_return_amt_inc_tax - all           |                 253.25 |                 259.73 |
| statistics_tab about web_returns.wr_fee - all                          |                 237.22 |                 237.84 |
| statistics_tab about web_returns.wr_return_ship_cost - all             |                 255.16 |                 251.94 |
| statistics_tab about web_returns.wr_refunded_cash - all                |                 254.28 |                 254.18 |
| statistics_tab about web_returns.wr_reversed_charge - all              |                 242.65 |                 243.20 |
| statistics_tab about web_returns.wr_account_credit - all               |                 241.71 |                 250.57 |
| statistics_tab about web_returns.wr_net_loss - all                     |                 254.62 |                 261.68 |
| statistics_tab about web_sales.ws_sold_date_sk - all                   |               59037.15 |                2336.63 |
| statistics_tab about web_sales.ws_sold_time_sk - all                   |                1210.75 |                1244.90 |
| statistics_tab about web_sales.ws_ship_date_sk - all                   |                4603.16 |                5326.26 |
| statistics_tab about web_sales.ws_item_sk - all                        |                4745.33 |                5525.06 |
| statistics_tab about web_sales.ws_bill_customer_sk - all               |                2843.84 |                2181.18 |
| statistics_tab about web_sales.ws_bill_cdemo_sk - all                  |                1307.62 |                1377.63 |
| statistics_tab about web_sales.ws_bill_hdemo_sk - all                  |                1228.89 |                1251.24 |
| statistics_tab about web_sales.ws_bill_addr_sk - all                   |                1805.86 |                1782.38 |
| statistics_tab about web_sales.ws_ship_customer_sk - all               |                2014.24 |                2322.81 |
| statistics_tab about web_sales.ws_ship_cdemo_sk - all                  |                1296.61 |                1326.73 |
| statistics_tab about web_sales.ws_ship_hdemo_sk - all                  |                2126.54 |                1202.36 |
| statistics_tab about web_sales.ws_ship_addr_sk - all                   |                2082.15 |                2264.36 |
| statistics_tab about web_sales.ws_web_page_sk - all                    |                1400.70 |                2070.92 |
| statistics_tab about web_sales.ws_web_site_sk - all                    |                3742.21 |                4475.46 |
| statistics_tab about web_sales.ws_ship_mode_sk - all                   |                1417.69 |                1256.19 |
| statistics_tab about web_sales.ws_warehouse_sk - all                   |                3083.81 |                3555.09 |
| statistics_tab about web_sales.ws_promo_sk - all                       |                4604.05 |                5439.05 |
| statistics_tab about web_sales.ws_order_number - all                   |                1498.51 |                1464.96 |
| statistics_tab about web_sales.ws_quantity - all                       |                1700.10 |                1467.86 |
| statistics_tab about web_sales.ws_wholesale_cost - all                 |                2222.64 |                2161.54 |
| statistics_tab about web_sales.ws_list_price - all                     |                2298.52 |                2444.95 |
| statistics_tab about web_sales.ws_sales_price - all                    |                2339.98 |                2194.89 |
| statistics_tab about web_sales.ws_ext_discount_amt - all               |                2681.44 |                2478.44 |
| statistics_tab about web_sales.ws_ext_sales_price - all                |                2627.83 |                3225.04 |
| statistics_tab about web_sales.ws_ext_wholesale_cost - all             |                2496.67 |                2339.93 |
| statistics_tab about web_sales.ws_ext_list_price - all                 |                3817.96 |                3662.89 |
| statistics_tab about web_sales.ws_ext_tax - all                        |                2348.92 |                2250.10 |
| statistics_tab about web_sales.ws_coupon_amt - all                     |                2211.12 |                2046.20 |
| statistics_tab about web_sales.ws_ext_ship_cost - all                  |                2719.83 |                3192.72 |
| statistics_tab about web_sales.ws_net_paid - all                       |                3240.05 |                2524.66 |
| statistics_tab about web_sales.ws_net_paid_inc_tax - all               |                3153.48 |                3255.19 |
| statistics_tab about web_sales.ws_net_paid_inc_ship - all              |                2740.99 |                2727.92 |
| statistics_tab about web_sales.ws_net_paid_inc_ship_tax - all          |                2831.96 |                3321.92 |
| statistics_tab about web_sales.ws_net_profit - all                     |                2778.63 |                2518.52 |
| statistics_tab about web_site.web_site_sk - all                        |                   5.18 |                   1.47 |
| statistics_tab about web_site.web_site_id - all                        |                   1.05 |                   1.30 |
| statistics_tab about web_site.web_rec_start_date - all                 |                   0.80 |                   1.35 |
| statistics_tab about web_site.web_rec_end_date - all                   |                   0.91 |                   1.08 |
| statistics_tab about web_site.web_name - all                           |                   1.03 |                   1.00 |
| statistics_tab about web_site.web_open_date_sk - all                   |                   0.85 |                   0.79 |
| statistics_tab about web_site.web_close_date_sk - all                  |                   0.81 |                   0.79 |
| statistics_tab about web_site.web_class - all                          |                   0.93 |                   1.07 |
| statistics_tab about web_site.web_manager - all                        |                   0.94 |                   1.65 |
| statistics_tab about web_site.web_mkt_id - all                         |                   0.74 |                   1.28 |
| statistics_tab about web_site.web_mkt_class - all                      |                   0.84 |                   1.55 |
| statistics_tab about web_site.web_mkt_desc - all                       |                   0.91 |                   2.57 |
| statistics_tab about web_site.web_market_manager - all                 |                   0.91 |                   1.31 |
| statistics_tab about web_site.web_company_id - all                     |                   0.74 |                   0.98 |
| statistics_tab about web_site.web_company_name - all                   |                   0.86 |                   1.15 |
| statistics_tab about web_site.web_street_number - all                  |                   0.89 |                   1.10 |
| statistics_tab about web_site.web_street_name - all                    |                   0.88 |                   1.01 |
| statistics_tab about web_site.web_street_type - all                    |                   1.11 |                   1.05 |
| statistics_tab about web_site.web_suite_number - all                   |                   0.85 |                   1.00 |
| statistics_tab about web_site.web_city - all                           |                   0.85 |                   0.97 |
| statistics_tab about web_site.web_county - all                         |                   0.87 |                   1.11 |
| statistics_tab about web_site.web_state - all                          |                   0.93 |                   1.03 |
| statistics_tab about web_site.web_zip - all                            |                   0.91 |                   1.03 |
| statistics_tab about web_site.web_country - all                        |                   0.88 |                   0.84 |
| statistics_tab about web_site.web_gmt_offset - all                     |                   0.77 |                   0.71 |
| statistics_tab about web_site.web_tax_percentage - all                 |                   0.83 |                   0.81 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Benchmarking phase: SUT deployment

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| postgresql-1-1-1-1 |       880.61 |      1.91 |          20.92 |                 41.18 |
| postgresql-1-1-2-1 |       934.35 |      2.00 |          21.56 |                 41.82 |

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
