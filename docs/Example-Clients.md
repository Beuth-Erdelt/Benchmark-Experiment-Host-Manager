# Example: Resources of the Clients

Bexhoma runs the clients of a benchmark as Kubernetes jobs next to the SUT: the data generator, the loader and the benchmarker.
This page shows the CPU and RAM they need, one experiment per benchmark, so that the nodes of the clients can be sized.

With `-mc`, bexhoma also monitors the components outside the SUT.
The tables *Loading phase: component data generator*, *Loading phase: component loader* and *Benchmarking phase: component benchmarker* show the clients: `CPU [CPUs]` is the CPU time in seconds, `Max CPU` the peak number of cores and `Max RAM [Gb]` the peak working set of all pods of the component.
Metrics are fetched every 30 seconds, and a phase needs at least two scrapes to show up, so every run is large enough that its phases last several minutes.

Which client does the work depends on the benchmark:

* TPC-H, TPC-DS and SSB: the data generator writes raw files to the shared data volume, and the loader reads them into the DBMS. `-xrd` generates the data again although it exists, so that the generator is measured. ClickBench downloads its data set instead of generating it.
* YCSB, Benchbase and HammerDB: the loader generates the rows and inserts them in one process; there is no data generator.

The benchmarker sends the queries or transactions. How much CPU it needs depends on how fast the DBMS answers, so its numbers belong to the DBMS of the run.

The clients share their node (`-rnl`, `-rnb`) with nothing else: `scripts/test-docs-clients.sh` first waits until no bexhoma experiment has pods in the cluster, and runs its experiments one after another.

## Perform Benchmark

You will have to change the node selectors there (to names of nodes, that exist in your cluster - or to leave out the corresponding parameters):
```bash
BEXHOMA_NODE_SUT="cl-worker11"
BEXHOMA_NODE_LOAD="cl-worker19"
BEXHOMA_NODE_BENCHMARK="cl-worker19"
BEXHOMA_STORAGE_CLASS="nvme"
LOG_DIR="./logs_tests"

mkdir -p $LOG_DIR
```

All runs are in `scripts/test-docs-clients.sh` (`scripts/test-docs-clients.ps1` for Windows).

## TPC-H

This run uses MonetDB at SF 100, so that every phase lasts long enough for the monitoring.
`-xrd` generates the raw data again although it exists on the shared data volume, so that the summary also contains the data generator; `-ms 1` keeps other SUTs off the cluster during the measurement: `-ms` counts the SUTs of the whole cluster, so the experiment waits until no SUT of another experiment runs.
`-ne 1,2` runs one and then two parallel query streams.

```bash
bexhoma tpch \
  -dbms MonetDB \
  -sf 100 \
  -nc 1 \
  -ne 1,2 \
  -nlp 8 \
  -nlt 8 \
  -xii -xic -xis \
  -xrd \
  -m \
  -mc \
  -ms 1 \
  -t 3600 \
  -lc 16 \
  -lr 256Gi \
  -rc 16 \
  -rr 256Gi \
  -rsr \
  -rss 1000Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_tpch_monetdb_clients.log
```

The data generator and the loader run in 8 pods (`-nlp 8`); the benchmarker runs one pod per stream.

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_monetdb_clients_summary.md" target="_blank" rel="noopener">docs_tpch_monetdb_clients.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=100
* Type: tpch
* Duration: 5650s 
* Code: 1795785031
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=100) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 3600.
  * Import sets indexes, constraints, statistics recomputation after loading.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.12.4.
  * System metrics are monitored by a cluster-wide installation for all components.
  * Experiment is limited to DBMS ['MonetDB'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database is persisted to disk of type nvme and size 1000Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [8] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1, 2] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 1.
  * SUT requests 16 CPU and 256Gi RAM. CPU limit is 16. RAM limit is 256Gi.

### Connections
* monetdb-1-1-1-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:745296
  * datadisk:192977
  * volume_size:984G
  * volume_used:189G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:256Gi
  * limits_cpu:16
  * limits_memory:256Gi
  * resources_total: 16.0 CPU, 256.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 256.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795785031
* monetdb-1-1-2-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:745298
  * datadisk:197882
  * volume_size:984G
  * volume_used:194G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:256Gi
  * limits_cpu:16
  * limits_memory:256Gi
  * resources_total: 16.0 CPU, 256.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 256.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795785031
* monetdb-1-1-2-1-2 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:745298
  * datadisk:197882
  * volume_size:984G
  * volume_used:194G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:256Gi
  * limits_cpu:16
  * limits_memory:256Gi
  * resources_total: 16.0 CPU, 256.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 256.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795785031

### Ingestion
* MonetDB-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-monetdb-1-1795785031-65db7fd967-q9zlm: 0

### Workflow

#### Actual

* DBMS MonetDB-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS MonetDB-1 - Experiment 1 Client 2: tpch (2 pods)

#### Planned

* DBMS MonetDB-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS MonetDB-1 - Experiment 1 Client 2: tpch (2 pods)

### Loading

#### Per Run

| DBMS        |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MonetDB-1-1 |                1 |  100 |     4339.00 |           2.00 |          613.00 |       1629.00 |         2093.00 |              8 |         0 |             | None           |             0 | False         |               82.97 | False               |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |     SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|-------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1-1-1 | monetdb-1-1-1 | monetdb-1-1-1-1 |                1 |        1 |               1 |       1 | 100.00 |               22 |                  22 |        435 |            4.61 |            78128.23 |          18206.90 |          -1 |
| monetdb-1-1-2-1-1 | monetdb-1-1-2 | monetdb-1-1-2-1 |                1 |        2 |               1 |       1 | 100.00 |               22 |                  22 |        509 |            6.27 |            57422.73 |          15559.92 |          -1 |
| monetdb-1-1-2-1-2 | monetdb-1-1-2 | monetdb-1-1-2-1 |                1 |        2 |               1 |       2 | 100.00 |               22 |                  22 |        587 |            6.40 |            56277.14 |          13492.33 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |     SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|-------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1 | monetdb-1-1-1 |                1 |        1 |               1 |           1 | 100.00 |               22 |                  22 |        435 |            4.61 |            78128.23 |          18206.90 |          -1 |
| monetdb-1-1-2 | monetdb-1-1-2 |                1 |        2 |               1 |           2 | 100.00 |               44 |                  44 |        587 |            6.33 |            56847.05 |          26984.67 |          -1 |

#### Query Completion per Phase

| phase         |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:--------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| monetdb-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| monetdb-1-1-2 |      2 | 2/2                                 | 2/2                                      | 2/2                            | 2/2                                        | 2/2                                | 2/2                                     | 2/2                                | 2/2                                | 2/2                                      | 2/2                                         | 2/2                                          | 2/2                                             | 2/2                                 | 2/2                                  | 2/2                              | 2/2                                       | 2/2                                        | 2/2                                 | 2/2                              | 2/2                                    | 2/2                                                   | 2/2                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   monetdb-1-1-1-1-1 |   monetdb-1-1-2-1-1 |   monetdb-1-1-2-1-2 |
|:----------------------------------------------------|--------------------:|--------------------:|--------------------:|
| Pricing Summary Report (TPC-H Q1)                   |            74871.12 |           125737.43 |           122347.31 |
| Minimum Cost Supplier Query (TPC-H Q2)              |              518.31 |             2096.06 |             2728.00 |
| Shipping Priority (TPC-H Q3)                        |             4814.26 |            10670.61 |            12602.96 |
| Order Priority Checking Query (TPC-H Q4)            |             8717.73 |            11447.67 |            11451.22 |
| Local Supplier Volume (TPC-H Q5)                    |             6917.07 |             3843.96 |             3327.02 |
| Forecasting Revenue Change (TPC-H Q6)               |             1813.76 |             2455.37 |             2662.04 |
| Volume Shipping Query (TPC-H Q7)                    |             5167.67 |             6985.44 |             9021.18 |
| National Market Share (TPC-H Q8)                    |            20564.32 |            17886.26 |            16147.50 |
| Product Type Profit Measure (TPC-H Q9)              |             6328.40 |            10300.88 |            12147.58 |
| Returned Item Reporting Query (TPC-H Q10)           |             9894.00 |             9160.93 |            10933.60 |
| Important Stock Identification (TPC-H Q11)          |              701.04 |              661.20 |              636.13 |
| Shipping Modes and Order Priority (TPC-H Q12)       |             1660.92 |             2473.96 |             1199.08 |
| Customer Distribution (TPC-H Q13)                   |            23818.93 |            47687.80 |            47732.64 |
| Promotion Effect Query (TPC-H Q14)                  |              721.50 |              597.53 |              718.38 |
| Top Supplier Query (TPC-H Q15)                      |             1698.52 |             1576.23 |             1871.19 |
| Parts/Supplier Relationship (TPC-H Q16)             |             3204.74 |             5430.50 |             3530.34 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |             1790.00 |             3509.23 |             2908.14 |
| Large Volume Customer (TPC-H Q18)                   |             7895.59 |            14577.72 |            11141.78 |
| Discounted Revenue (TPC-H Q19)                      |              716.24 |             2172.63 |             3376.21 |
| Potential Part Promotion (TPC-H Q20)                |             3208.77 |             4255.84 |             5165.50 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |           239826.19 |           219260.89 |           299337.01 |
| Global Sales Opportunity Query (TPC-H Q22)          |             3426.25 |             2332.54 |             2233.18 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 |      8445.92 |      5.78 |         189.16 |                189.16 |
| monetdb-1-1-2-1 |      8445.92 |      5.78 |         189.16 |                189.16 |

### Loading phase: component data generator

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 |      4415.59 |      8.00 |          13.79 |                 16.00 |
| monetdb-1-1-2-1 |      4415.59 |      8.00 |          13.79 |                 16.00 |

### Loading phase: component loader

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 |      1667.58 |      2.18 |           0.00 |                  2.85 |
| monetdb-1-1-2-1 |      1667.58 |      2.18 |           0.00 |                  2.85 |

### Benchmarking phase: SUT deployment

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 |       938.07 |      6.01 |         222.66 |                255.96 |
| monetdb-1-1-2-1 |      1757.73 |      7.55 |         223.00 |                256.00 |

### Benchmarking phase: component benchmarker

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 |        14.25 |      0.02 |           0.27 |                  0.27 |
| monetdb-1-1-2-1 |        29.40 |      0.88 |           0.27 |                  0.27 |

### Missing Monitoring Metrics
* CPU Throttling Rate [s/s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-datagenerator.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-datagenerator.log, expected: series exists only while non-zero)
* Filesystem Read Total, Largest Device (RAID Counted Once) [MiB] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-datagenerator.log, expected: series exists only while non-zero)
* Filesystem Write Total, Largest Device (RAID Counted Once) [MiB] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-datagenerator.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-loader.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-loader.log, expected: series exists only while non-zero)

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
* TEST passed: Loading phase: component data generator contains no 0 or NaN in CPU [CPUs]
* TEST passed: Loading phase: component loader contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: component benchmarker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST skipped: Monitoring metrics missing (series exists only while non-zero)
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

## TPC-DS

This run uses MonetDB at SF 30, so that every phase lasts long enough for the monitoring.
`-xrd` generates the raw data again although it exists on the shared data volume, so that the summary also contains the data generator; `-ms 1` keeps other SUTs off the cluster during the measurement: `-ms` counts the SUTs of the whole cluster, so the experiment waits until no SUT of another experiment runs.
`-ne 1,2` runs one and then two parallel query streams.

```bash
bexhoma tpcds \
  -dbms MonetDB \
  -sf 30 \
  -nc 1 \
  -ne 1,2 \
  -nlp 8 \
  -nlt 8 \
  -xii -xic -xis \
  -xrd \
  -m \
  -mc \
  -ms 1 \
  -t 14400 \
  -lr 1024Gi \
  -rr 900Gi \
  -rsr \
  -rss 4000Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_tpcds_monetdb_clients.log
```

The data generator and the loader run in 8 pods (`-nlp 8`); the benchmarker runs one pod per stream.

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpcds_monetdb_clients_summary.md" target="_blank" rel="noopener">docs_tpcds_monetdb_clients.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-DS Queries SF=30
* Type: tpcds
* Duration: 4740s 
* Code: 1795790763
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=30) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 14400.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.12.4.
  * System metrics are monitored by a cluster-wide installation for all components.
  * Experiment is limited to DBMS ['MonetDB'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database is persisted to disk of type nvme and size 3000Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [8] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1, 2] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 1.
  * SUT requests 4 CPU and 900Gi RAM. RAM limit is 1024Gi.

### Connections
* monetdb-1-1-1-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:745318
  * datadisk:77057
  * volume_size:2.9T
  * volume_used:76G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:900Gi
  * limits_memory:1024Gi
  * resources_total: 4.0 CPU, 900.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 900.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795790763
* monetdb-1-1-2-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:745312
  * datadisk:76807
  * volume_size:2.9T
  * volume_used:76G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:900Gi
  * limits_memory:1024Gi
  * resources_total: 4.0 CPU, 900.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 900.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795790763
* monetdb-1-1-2-1-2 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:745312
  * datadisk:76807
  * volume_size:2.9T
  * volume_used:76G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:900Gi
  * limits_memory:1024Gi
  * resources_total: 4.0 CPU, 900.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 900.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795790763

### Ingestion
* MonetDB-1: 81 of 81 units ok

### SUT Container Restarts
* bexhoma-sut-monetdb-1-1795790763-77f6bdcfc9-6zb68: 0

### Workflow

#### Actual

* DBMS MonetDB-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS MonetDB-1 - Experiment 1 Client 2: tpcds (2 pods)

#### Planned

* DBMS MonetDB-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS MonetDB-1 - Experiment 1 Client 2: tpcds (2 pods)

### Loading

#### Per Run

| DBMS        |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MonetDB-1-1 |                1 |   30 |     1478.00 |           3.00 |          568.00 |        429.00 |          473.00 |              8 |         0 |             | None           |             0 | False         |               73.07 | False               |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1-1-1 | monetdb-1-1-1 | monetdb-1-1-1-1 |                1 |        1 |               1 |       1 | 30.00 |               99 |                  99 |        679 |            0.56 |           191802.59 |          15746.69 |          -1 |
| monetdb-1-1-2-1-1 | monetdb-1-1-2 | monetdb-1-1-2-1 |                1 |        2 |               1 |       1 | 30.00 |               99 |                  99 |       1026 |            0.83 |           130507.67 |          10421.05 |          -1 |
| monetdb-1-1-2-1-2 | monetdb-1-1-2 | monetdb-1-1-2-1 |                1 |        2 |               1 |       2 | 30.00 |               99 |                  99 |       1235 |            0.92 |           117479.86 |           8657.49 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1 | monetdb-1-1-1 |                1 |        1 |               1 |           1 | 30.00 |               99 |                  99 |        679 |            0.56 |           191802.59 |          15746.69 |          -1 |
| monetdb-1-1-2 | monetdb-1-1-2 |                1 |        2 |               1 |           2 | 30.00 |              198 |                 198 |       1235 |            0.87 |           123822.55 |          17314.98 |          -1 |

#### Query Completion per Phase

| phase         |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:--------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| monetdb-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |
| monetdb-1-1-2 |      2 | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   monetdb-1-1-1-1-1 |   monetdb-1-1-2-1-1 |   monetdb-1-1-2-1-2 |
|:--------------|--------------------:|--------------------:|--------------------:|
| TPC-DS Q1     |              299.44 |              345.90 |              210.99 |
| TPC-DS Q2     |             1476.09 |             2354.92 |             2667.97 |
| TPC-DS Q3     |              112.89 |              266.89 |              270.66 |
| TPC-DS Q4     |            15363.74 |            19360.63 |            17297.78 |
| TPC-DS Q5     |             1450.66 |             1558.72 |             3286.88 |
| TPC-DS Q6     |              435.45 |              296.47 |              578.55 |
| TPC-DS Q7     |              189.71 |              728.99 |             1177.75 |
| TPC-DS Q8     |              437.90 |              332.89 |              333.91 |
| TPC-DS Q9     |              516.15 |              909.29 |              784.46 |
| TPC-DS Q10    |              187.52 |              575.92 |              575.81 |
| TPC-DS Q11    |             6747.88 |             6956.54 |             7352.16 |
| TPC-DS Q12    |              161.57 |              427.93 |              250.09 |
| TPC-DS Q13    |              289.26 |              543.74 |              294.24 |
| TPC-DS Q14a+b |            33123.04 |            37807.32 |            37640.69 |
| TPC-DS Q15    |              132.99 |              181.04 |              144.85 |
| TPC-DS Q16    |            43325.60 |            72269.48 |            40858.76 |
| TPC-DS Q17    |             1905.44 |             2132.38 |             6906.90 |
| TPC-DS Q18    |              932.04 |             1187.68 |             2592.51 |
| TPC-DS Q19    |              178.09 |              228.08 |             4553.23 |
| TPC-DS Q20    |              127.94 |              117.16 |             5134.03 |
| TPC-DS Q21    |              111.38 |              118.00 |            11370.26 |
| TPC-DS Q22    |             1095.88 |             1161.06 |             1729.29 |
| TPC-DS Q23a+b |            50097.56 |            52624.30 |            64847.53 |
| TPC-DS Q24a+b |            25717.23 |            26301.59 |            21825.10 |
| TPC-DS Q25    |             2373.71 |             3898.28 |             2569.52 |
| TPC-DS Q26    |              172.07 |              539.54 |              181.90 |
| TPC-DS Q27    |             1501.00 |             2972.15 |             1330.43 |
| TPC-DS Q28    |              534.04 |              713.31 |              882.62 |
| TPC-DS Q29    |             2178.36 |             2470.04 |             3804.41 |
| TPC-DS Q30    |               39.57 |               87.48 |               34.78 |
| TPC-DS Q31    |             1901.45 |             4010.94 |             1789.58 |
| TPC-DS Q32    |              192.00 |              185.70 |              173.20 |
| TPC-DS Q33    |              115.19 |              146.48 |              124.41 |
| TPC-DS Q34    |              100.47 |              150.17 |              161.28 |
| TPC-DS Q35    |              714.09 |              911.82 |              732.99 |
| TPC-DS Q36    |             1235.05 |             1820.63 |             1668.73 |
| TPC-DS Q37    |              427.47 |              467.76 |              453.08 |
| TPC-DS Q38    |             2580.45 |             2467.36 |             2429.21 |
| TPC-DS Q39a+b |             1222.65 |             1181.06 |             1346.41 |
| TPC-DS Q40    |             1010.99 |             5970.21 |             5917.49 |
| TPC-DS Q41    |                5.26 |                6.12 |                8.14 |
| TPC-DS Q42    |              117.27 |               82.26 |               75.74 |
| TPC-DS Q43    |              220.12 |              218.60 |              215.10 |
| TPC-DS Q44    |              203.48 |              233.71 |              217.10 |
| TPC-DS Q45    |              117.54 |              148.36 |              163.83 |
| TPC-DS Q46    |              204.08 |              214.31 |              217.21 |
| TPC-DS Q47    |              803.67 |              931.87 |              878.14 |
| TPC-DS Q48    |              215.37 |              253.33 |              243.96 |
| TPC-DS Q49    |             1170.93 |             1470.23 |             1701.01 |
| TPC-DS Q50    |              577.07 |              618.98 |             1190.60 |
| TPC-DS Q51    |             2344.82 |             3193.76 |             2531.75 |
| TPC-DS Q52    |               98.39 |               97.71 |              119.38 |
| TPC-DS Q53    |              101.07 |              105.06 |               96.33 |
| TPC-DS Q54    |               95.24 |               89.05 |               91.02 |
| TPC-DS Q55    |               85.05 |               78.38 |               69.00 |
| TPC-DS Q56    |              183.37 |              115.79 |              167.73 |
| TPC-DS Q57    |              151.85 |              166.26 |              155.59 |
| TPC-DS Q58    |              570.09 |              555.12 |              586.85 |
| TPC-DS Q59    |              944.19 |             1905.25 |             1239.46 |
| TPC-DS Q60    |              132.87 |              462.02 |              833.37 |
| TPC-DS Q61    |              197.80 |              200.63 |              507.50 |
| TPC-DS Q62    |              262.22 |              831.17 |              931.19 |
| TPC-DS Q63    |              101.79 |              289.19 |              203.70 |
| TPC-DS Q64    |             4541.89 |             2771.75 |             3665.32 |
| TPC-DS Q65    |             1101.03 |             1999.94 |             1256.10 |
| TPC-DS Q66    |              349.63 |             1191.45 |              735.45 |
| TPC-DS Q67    |             5771.28 |             6086.62 |             5849.81 |
| TPC-DS Q68    |              179.33 |              219.36 |              273.56 |
| TPC-DS Q69    |              248.20 |              272.14 |              404.64 |
| TPC-DS Q70    |             1407.29 |             1527.53 |             1508.38 |
| TPC-DS Q71    |              185.26 |              281.36 |              573.00 |
| TPC-DS Q72    |             1208.52 |             2792.06 |             2615.53 |
| TPC-DS Q73    |               99.09 |              165.89 |              241.05 |
| TPC-DS Q74    |             1862.08 |             2888.08 |             2702.17 |
| TPC-DS Q75    |             6243.02 |             7593.94 |             7434.95 |
| TPC-DS Q76    |              396.81 |             8599.01 |             8929.51 |
| TPC-DS Q77    |              810.90 |             1187.75 |             1265.78 |
| TPC-DS Q78    |            12887.06 |            17007.30 |            18317.05 |
| TPC-DS Q79    |              222.48 |              832.38 |              235.02 |
| TPC-DS Q80    |             7893.98 |            10926.31 |             9493.85 |
| TPC-DS Q81    |               73.40 |               95.06 |               94.85 |
| TPC-DS Q82    |              477.77 |              498.02 |              463.52 |
| TPC-DS Q83    |               55.18 |              262.20 |              264.63 |
| TPC-DS Q84    |               32.92 |               84.29 |               85.36 |
| TPC-DS Q85    |              288.88 |              579.94 |              693.01 |
| TPC-DS Q86    |              345.10 |              746.92 |              565.19 |
| TPC-DS Q87    |             2817.96 |             2994.51 |             2945.84 |
| TPC-DS Q88    |              416.48 |              743.04 |              689.96 |
| TPC-DS Q89    |              129.60 |              203.06 |              218.28 |
| TPC-DS Q90    |               78.83 |               68.10 |               98.87 |
| TPC-DS Q91    |               27.36 |               26.98 |               42.63 |
| TPC-DS Q92    |              147.73 |              130.45 |              153.88 |
| TPC-DS Q93    |             1937.13 |             3068.48 |             3333.45 |
| TPC-DS Q94    |            37151.24 |           105021.42 |           143547.25 |
| TPC-DS Q95    |           352010.44 |           550293.75 |           723908.16 |
| TPC-DS Q96    |              766.72 |             1122.51 |              779.20 |
| TPC-DS Q97    |             4305.48 |             6649.95 |             4181.70 |
| TPC-DS Q98    |              492.40 |              825.85 |              571.02 |
| TPC-DS Q99    |              409.04 |              828.10 |              402.74 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 |      2979.93 |      7.00 |          72.06 |                 73.52 |
| monetdb-1-1-2-1 |      2979.93 |      7.00 |          72.06 |                 73.52 |

### Loading phase: component data generator

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 |      4288.69 |      8.00 |           0.02 |                  5.98 |
| monetdb-1-1-2-1 |      4288.69 |      8.00 |           0.02 |                  5.98 |

### Loading phase: component loader

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 |       476.78 |      1.34 |           0.00 |                  0.00 |
| monetdb-1-1-2-1 |       476.78 |      1.34 |           0.00 |                  0.00 |

### Benchmarking phase: SUT deployment

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 |     12919.39 |    164.76 |        1011.00 |               1023.99 |
| monetdb-1-1-2-1 |     22180.95 |    157.13 |        1019.76 |               1024.00 |

### Benchmarking phase: component benchmarker

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 |        18.26 |      0.02 |           0.35 |                  0.36 |
| monetdb-1-1-2-1 |        36.73 |      0.46 |           0.31 |                  0.31 |

### Missing Monitoring Metrics
* CPU Throttling Rate [s/s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-datagenerator.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-datagenerator.log, expected: series exists only while non-zero)
* Filesystem Write Total, Largest Device (RAID Counted Once) [MiB] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-datagenerator.log, expected: series exists only while non-zero)
* Filesystem Read Total, Largest Device (RAID Counted Once) [MiB] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-datagenerator.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-loader.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-loader.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-loading.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-loading.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection monetdb-1-1-2-1 (bexhoma-metrics-monetdb-1-1-2-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection monetdb-1-1-2-1 (bexhoma-metrics-monetdb-1-1-2-1-benchmarking.log, expected: series exists only while non-zero)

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
* TEST passed: Loading phase: component data generator contains no 0 or NaN in CPU [CPUs]
* TEST passed: Loading phase: component loader contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: component benchmarker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST skipped: Monitoring metrics missing (series exists only while non-zero)
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

## SSB

This run uses MonetDB at SF 100, as for TPC-H, so that every phase lasts long enough for the monitoring.
`-xrd` generates the raw data again although it exists on the shared data volume, so that the summary also contains the data generator.
`-ne 1,2` runs one and then two parallel query streams.
The data generator and the loader run in 8 pods (`-nlp 8`); the benchmarker runs one pod per stream.

```bash
bexhoma ssb \
  -dbms MonetDB \
  -sf 100 \
  -nc 1 \
  -ne 1,2 \
  -nlp 8 \
  -nlt 8 \
  -xii -xic -xis \
  -xrd \
  -m \
  -mc \
  -ms 1 \
  -t 3600 \
  -lc 16 \
  -lr 256Gi \
  -rc 16 \
  -rr 256Gi \
  -rsr \
  -rss 1000Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ssb_monetdb_clients.log
```

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_ssb_monetdb_clients_summary.md" target="_blank" rel="noopener">docs_ssb_monetdb_clients.log</a></summary>

```markdown
## Show Summary

### Workload
SSB Queries SF=100
* Type: ssb
* Duration: 2632s 
* Code: 1798045029
* This includes the 13 queries of the Star Schema Benchmark (O'Neil et al., revision 3, 2009) with the constants of the specification (Q2.3: brand 'MFGR#2239', as used by ClickHouse and Doris; the specification's text and SQL disagree there).
* This experiment compares run time and resource consumption of SSB queries in different DBMS.
  * Schema is the star schema (-xsv normal).
  * SSB (SF=100) data is loaded and benchmark is executed.
  * Queries use the constants of the specification (-xqv spec).
  * Query ordering is Q1.1 - Q4.3.
  * Timeout per query is 3600.
  * Import sets indexes, constraints, statistics recomputation after loading.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.14.3.
  * System metrics are monitored by a cluster-wide installation for all components.
  * Experiment is limited to DBMS ['MonetDB'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database is persisted to disk of type nvme and size 1000Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [8] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1, 2] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 16 CPU and 256Gi RAM. CPU limit is 16. RAM limit is 256Gi.

### Connections
* monetdb-1-1-1-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1249672
  * datadisk:144429
  * volume_size:984G
  * volume_used:142G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:256Gi
  * limits_cpu:16
  * limits_memory:256Gi
  * resources_total: 16.0 CPU, 256.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 256.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798045029
* monetdb-1-1-2-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1249673
  * datadisk:144429
  * volume_size:984G
  * volume_used:142G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:256Gi
  * limits_cpu:16
  * limits_memory:256Gi
  * resources_total: 16.0 CPU, 256.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 256.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798045029
* monetdb-1-1-2-1-2 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1249673
  * datadisk:144429
  * volume_size:984G
  * volume_used:142G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:256Gi
  * limits_cpu:16
  * limits_memory:256Gi
  * resources_total: 16.0 CPU, 256.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 256.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798045029

### Ingestion
* MonetDB-1: 12 of 12 units ok

### SUT Container Restarts
* bexhoma-sut-monetdb-1-1798045029-775d8b45ff-hrklk: 0

### Workflow

#### Actual

* DBMS MonetDB-1 - Experiment 1 Client 1: ssb (1 pods)
* DBMS MonetDB-1 - Experiment 1 Client 2: ssb (2 pods)

#### Planned

* DBMS MonetDB-1 - Experiment 1 Client 1: ssb (1 pods)
* DBMS MonetDB-1 - Experiment 1 Client 2: ssb (2 pods)

### Loading

#### Per Run

| DBMS        |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MonetDB-1-1 |                1 |  100 |     2165.00 |           7.00 |           73.00 |        945.00 |         1134.00 |              8 |         0 |             | None           |             0 | False         |              166.28 | False               |

### Benchmarking

#### Phase Factors

| phase         | configuration   |   client |   pods |
|:--------------|:----------------|---------:|-------:|
| monetdb-1-1-1 | MonetDB-1       |        1 |      1 |
| monetdb-1-1-2 | MonetDB-1       |        2 |      2 |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |     SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|-------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1-1-1 | monetdb-1-1-1 | monetdb-1-1-1-1 |                1 |        1 |               1 |       1 | 100.00 |               13 |                  13 |         30 |            1.93 |           186122.86 |         156000.00 |          -1 |
| monetdb-1-1-2-1-1 | monetdb-1-1-2 | monetdb-1-1-2-1 |                1 |        2 |               1 |       1 | 100.00 |               13 |                  13 |         47 |            3.18 |           113335.38 |          99574.47 |          -1 |
| monetdb-1-1-2-1-2 | monetdb-1-1-2 | monetdb-1-1-2-1 |                1 |        2 |               1 |       2 | 100.00 |               13 |                  13 |         48 |            3.27 |           109933.77 |          97500.00 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |     SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|-------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1 | monetdb-1-1-1 |                1 |        1 |               1 |           1 | 100.00 |               13 |                  13 |         30 |            1.93 |           186122.86 |         156000.00 |          -1 |
| monetdb-1-1-2 | monetdb-1-1-2 |                1 |        2 |               1 |           2 | 100.00 |               26 |                  26 |         48 |            3.23 |           111621.62 |         195000.00 |          -1 |

#### Query Completion per Phase

| phase         |   pods | Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)   | Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)   | Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)   | Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)   | Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)   | Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)   | Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)   | Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)   | Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)   | Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)   | Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1)   | Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)   | Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)   | complete   |
|:--------------|-------:|:-------------------------------------------------------------------------|:--------------------------------------------------------------------------|:-------------------------------------------------------------------------|:----------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------|:---------------------------------------------------------------------|:------------------------------------------------------------------------------------|:----------------------------------------------------------------------------------|:---------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------------|:------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------|
| monetdb-1-1-1 |      1 | 1/1                                                                      | 1/1                                                                       | 1/1                                                                      | 1/1                                                                                     | 1/1                                                                                | 1/1                                                                  | 1/1                                                                                 | 1/1                                                                               | 1/1                                                                              | 1/1                                                                                  | 1/1                                                                                      | 1/1                                                                           | 1/1                                                                                  | yes        |
| monetdb-1-1-2 |      2 | 2/2                                                                      | 2/2                                                                       | 2/2                                                                      | 2/2                                                                                     | 2/2                                                                                | 2/2                                                                  | 2/2                                                                                 | 2/2                                                                               | 2/2                                                                              | 2/2                                                                                  | 2/2                                                                                      | 2/2                                                                           | 2/2                                                                                  | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                                                                |   monetdb-1-1-1-1-1 |   monetdb-1-1-2-1-1 |   monetdb-1-1-2-1-2 |
|:---------------------------------------------------------------------------------------|--------------------:|--------------------:|--------------------:|
| Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)                 |             1598.82 |             1599.57 |             2928.08 |
| Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)                |             1264.20 |             1737.08 |             2076.21 |
| Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)                 |             1509.53 |             2154.68 |             3351.89 |
| Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)  |             1985.62 |             3262.80 |             4581.56 |
| Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)       |             1840.40 |             2997.27 |             3307.94 |
| Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)                     |             1708.16 |             2572.53 |             2388.29 |
| Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)      |             2476.47 |             4625.00 |             3808.53 |
| Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)        |             1090.56 |             3862.51 |             3604.43 |
| Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)         |             3330.01 |             5183.28 |             2699.86 |
| Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)     |              657.40 |             1711.59 |             1125.84 |
| Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1) |             3518.57 |             6593.31 |             6694.74 |
| Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)            |             3886.90 |             6457.92 |             6093.91 |
| Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)     |             3443.64 |             3296.98 |             3966.32 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 |      5352.77 |      4.90 |         140.06 |                140.06 |
| monetdb-1-1-2-1 |      5352.77 |      4.90 |         140.06 |                140.06 |

### Loading phase: component data generator

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 |       319.26 |      8.00 |           0.02 |                  5.67 |
| monetdb-1-1-2-1 |       319.26 |      8.00 |           0.02 |                  5.67 |

### Loading phase: component loader

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 |       987.54 |      1.24 |           0.00 |                  0.00 |
| monetdb-1-1-2-1 |       987.54 |      1.24 |           0.00 |                  0.00 |

### Benchmarking phase: SUT deployment

| DBMS            | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|:-------------|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 | n/a          |      0.00 |         140.03 |                140.03 |
| monetdb-1-1-2-1 | 306.82       |     15.40 |         149.50 |                149.50 |

### Benchmarking phase: component benchmarker

| DBMS            | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|:-------------|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 | n/a          |       nan |           0.00 |                  0.00 |
| monetdb-1-1-2-1 | 19.01        |       nan |           0.24 |                  0.24 |

### Missing Monitoring Metrics
* CPU Utilization [CPUs] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-benchmarker.log, expected: phase shorter than scrape interval)
* CPU Throttling Rate [s/s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-benchmarker.log, expected: series exists only while non-zero)
* Filesystem Read Total, Largest Device (RAID Counted Once) [MiB] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-benchmarker.log, expected: series exists only while non-zero)
* Filesystem Write Total, Largest Device (RAID Counted Once) [MiB] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-datagenerator.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-datagenerator.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-loader.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-loader.log, expected: series exists only while non-zero)
* CPU Utilization [CPUs] for connection monetdb-1-1-2-1 (bexhoma-metrics-monetdb-1-1-2-1-benchmarker.log, expected: phase shorter than scrape interval)
* CPU Throttling Rate [s/s] for connection monetdb-1-1-2-1 (bexhoma-metrics-monetdb-1-1-2-1-benchmarker.log, expected: series exists only while non-zero)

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
* TEST passed: Loading phase: component data generator contains no 0 or NaN in CPU [CPUs]
* TEST passed: Loading phase: component loader contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: component benchmarker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (290 metric files)
* TEST skipped: Monitoring metrics missing (phase shorter than scrape interval; series exists only while non-zero)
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

## ClickBench

ClickBench has one data set, so its data generator does not generate: it downloads the data set once to the shared data volume, and `-xrd` downloads it again, so that the summary contains it.
This run uses ClickHouse with the settings of [Example: ClickBench](Example-ClickBench.md); `-rsr` recreates its volume, so that the data is loaded again.
The loader runs in 4 pods (`-nlp 4`), each loads its quarter of the rows in commands of 10 million rows (`-xbatch 10000000`).
`-ne 1,2` runs one and then two parallel query streams, each query three times (`-xqr 3`).

```bash
bexhoma clickbench \
  -dbms ClickHouse \
  -xqr 3 \
  -ne 1,2 \
  -nlp 4 \
  -xbatch 10000000 \
  -xrd \
  -m \
  -mc \
  -ms 1 \
  -t 1800 \
  -lc 16 \
  -lr 32Gi \
  -rc 16 \
  -rr 32Gi \
  -rsr \
  -rss 100Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_clickbench_clickhouse_clients.log
```

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_clickbench_clickhouse_clients_summary.md" target="_blank" rel="noopener">docs_clickbench_clickhouse_clients.log</a></summary>

```markdown
## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 2136s 
* Code: 1798047760
* This includes the 43 queries of ClickBench (https://github.com/ClickHouse/ClickBench) on the table hits, with the constants of upstream ClickBench. Each query runs three times: run 1, and the hot run = the smaller of runs 2 and 3.
* This experiment compares run time and resource consumption of the ClickBench queries in different DBMS.
  * Data is the hits table of ClickBench, downloaded by the generator (URL and SHA-256 in its log).
  * Each loading pod sends its rows in load commands of 10,000,000 rows, each committed on its own (-xbatch).
  * ClickBench data is loaded and benchmark is executed.
  * Queries use the constants of upstream ClickBench (-xqv fixed).
  * Each query runs 3 times in one stream (upstream: 3). Run 1 is the first run of a query; the hot run is the smaller of runs 2 and 3. No caches are dropped before run 1.
  * Timeout per query is 1800.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.14.3.
  * System metrics are monitored by a cluster-wide installation for all components.
  * Experiment is limited to DBMS ['ClickHouse'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Each query is repeated 3 times.
  * Database uses ephemeral storage of size 100Gi.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1, 2] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 16 CPU and 32Gi RAM. CPU limit is 16. RAM limit is 32Gi.

### Connections
* clickhouse-1-1-1-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1300151
  * datadisk:49337
  * volume_size:1.8T
  * volume_used:1.3T
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798047760
* clickhouse-1-1-2-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1304953
  * datadisk:54131
  * volume_size:1.8T
  * volume_used:1.3T
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798047760
* clickhouse-1-1-2-1-2 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1304953
  * datadisk:54131
  * volume_size:1.8T
  * volume_used:1.3T
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798047760

### Ingestion
* ClickHouse-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-clickhouse-1-1798047760-79b9b64db6-8w5fz: 0

### Workflow

#### Actual

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS ClickHouse-1 - Experiment 1 Client 2: clickbench (2 pods)

#### Planned

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS ClickHouse-1 - Experiment 1 Client 2: clickbench (2 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| ClickHouse-1-1 |                1 |    1 |     1715.00 |           4.00 |         1282.00 |        219.00 |            4.00 |              4 |         0 |             | None           |             0 | False         |                2.10 | False               |

### Benchmarking

#### Phase Factors

| phase            | configuration   |   client |   pods |
|:-----------------|:----------------|---------:|-------:|
| clickhouse-1-1-1 | ClickHouse-1    |        1 |      1 |
| clickhouse-1-1-2 | ClickHouse-1    |        2 |      2 |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1-1-1 | clickhouse-1-1-1 | clickhouse-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         33 |            0.07 |            48158.81 |          14072.73 |          -1 |
| clickhouse-1-1-2-1-1 | clickhouse-1-1-2 | clickhouse-1-1-2-1 |                1 |        2 |               1 |       1 | 1.00 |               43 |                 129 |         54 |            0.11 |            34225.49 |           8600.00 |          -1 |
| clickhouse-1-1-2-1-2 | clickhouse-1-1-2 | clickhouse-1-1-2-1 |                1 |        2 |               1 |       2 | 1.00 |               43 |                 129 |         53 |            0.10 |            34781.61 |           8762.26 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1 | clickhouse-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         33 |            0.07 |            48158.81 |          14072.73 |          -1 |
| clickhouse-1-1-2 | clickhouse-1-1-2 |                1 |        2 |               1 |           2 | 1.00 |               86 |                 258 |         54 |            0.10 |            34502.43 |          17200.00 |          -1 |

#### Query Completion per Phase

| phase            |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| clickhouse-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| clickhouse-1-1-2 |      2 | 2/2                  | 2/2                  | 2/2                  | 2/2                  | 2/2                  | 2/2                  | 2/2                  | 2/2                  | 2/2                  | 2/2                   | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection           |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |   queries hot |   hot sum [s] |   hot geo [s] |
|:---------------------|----------------:|----------------:|----------------:|--------------:|--------------:|--------------:|
| clickhouse-1-1-1-1-1 |              43 |          10.354 |           0.101 |            43 |         7.975 |         0.071 |
| clickhouse-1-1-2-1-1 |              43 |          18.026 |           0.142 |            43 |        14.168 |         0.096 |
| clickhouse-1-1-2-1-2 |              43 |          18.557 |           0.137 |            43 |        13.020 |         0.092 |

Run 1 = first run of each query, hot = smaller of runs 2 and 3 (missing unless both succeeded), as upstream ClickBench. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   clickhouse-1-1-1-1-1 run 1 |   clickhouse-1-1-1-1-1 hot |   clickhouse-1-1-2-1-1 run 1 |   clickhouse-1-1-2-1-1 hot |   clickhouse-1-1-2-1-2 run 1 |   clickhouse-1-1-2-1-2 hot |
|:---------------------|-----------------------------:|---------------------------:|-----------------------------:|---------------------------:|-----------------------------:|---------------------------:|
| Q1 (ClickBench Q0)   |                        0.042 |                      0.004 |                        0.047 |                      0.004 |                        0.042 |                      0.004 |
| Q2 (ClickBench Q1)   |                        0.004 |                      0.003 |                        0.005 |                      0.003 |                        0.004 |                      0.004 |
| Q3 (ClickBench Q2)   |                        0.031 |                      0.021 |                        0.022 |                      0.027 |                        0.035 |                      0.049 |
| Q4 (ClickBench Q3)   |                        0.036 |                      0.024 |                        0.100 |                      0.033 |                        0.038 |                      0.036 |
| Q5 (ClickBench Q4)   |                        0.345 |                      0.219 |                        0.368 |                      0.463 |                        0.478 |                      0.215 |
| Q6 (ClickBench Q5)   |                        0.200 |                      0.144 |                        0.228 |                      0.304 |                        0.319 |                      0.166 |
| Q7 (ClickBench Q6)   |                        0.025 |                      0.014 |                        0.049 |                      0.016 |                        0.017 |                      0.016 |
| Q8 (ClickBench Q7)   |                        0.019 |                      0.014 |                        0.038 |                      0.018 |                        0.016 |                      0.014 |
| Q9 (ClickBench Q8)   |                        0.274 |                      0.266 |                        0.349 |                      0.390 |                        0.393 |                      0.403 |
| Q10 (ClickBench Q9)  |                        0.313 |                      0.299 |                        0.378 |                      0.442 |                        0.432 |                      0.404 |
| Q11 (ClickBench Q10) |                        0.090 |                      0.081 |                        0.092 |                      0.095 |                        0.095 |                      0.094 |
| Q12 (ClickBench Q11) |                        0.106 |                      0.094 |                        0.097 |                      0.093 |                        0.097 |                      0.097 |
| Q13 (ClickBench Q12) |                        0.181 |                      0.160 |                        0.185 |                      0.394 |                        0.575 |                      0.294 |
| Q14 (ClickBench Q13) |                        0.325 |                      0.419 |                        0.411 |                      0.398 |                        0.416 |                      0.392 |
| Q15 (ClickBench Q14) |                        0.187 |                      0.188 |                        0.346 |                      0.321 |                        0.359 |                      0.300 |
| Q16 (ClickBench Q15) |                        0.154 |                      0.149 |                        0.237 |                      0.154 |                        0.194 |                      0.197 |
| Q17 (ClickBench Q16) |                        0.425 |                      0.381 |                        0.673 |                      0.730 |                        0.762 |                      0.712 |
| Q18 (ClickBench Q17) |                        0.146 |                      0.143 |                        0.291 |                      0.288 |                        0.289 |                      0.272 |
| Q19 (ClickBench Q18) |                        0.687 |                      0.802 |                        1.416 |                      1.683 |                        1.427 |                      1.339 |
| Q20 (ClickBench Q19) |                        0.016 |                      0.005 |                        0.053 |                      0.006 |                        0.007 |                      0.005 |
| Q21 (ClickBench Q20) |                        0.484 |                      0.143 |                        0.701 |                      0.217 |                        0.570 |                      0.226 |
| Q22 (ClickBench Q21) |                        0.366 |                      0.050 |                        0.557 |                      0.043 |                        0.565 |                      0.044 |
| Q23 (ClickBench Q22) |                        0.519 |                      0.201 |                        0.990 |                      0.360 |                        0.990 |                      0.315 |
| Q24 (ClickBench Q23) |                        0.230 |                      0.043 |                        0.063 |                      0.050 |                        0.129 |                      0.053 |
| Q25 (ClickBench Q24) |                        0.024 |                      0.023 |                        0.025 |                      0.027 |                        0.027 |                      0.026 |
| Q26 (ClickBench Q25) |                        0.069 |                      0.067 |                        0.102 |                      0.108 |                        0.100 |                      0.108 |
| Q27 (ClickBench Q26) |                        0.026 |                      0.023 |                        0.027 |                      0.025 |                        0.026 |                      0.025 |
| Q28 (ClickBench Q27) |                        0.050 |                      0.046 |                        0.048 |                      0.053 |                        0.048 |                      0.053 |
| Q29 (ClickBench Q28) |                        1.588 |                      0.658 |                        1.303 |                      1.507 |                        1.244 |                      1.473 |
| Q30 (ClickBench Q29) |                        0.030 |                      0.029 |                        0.726 |                      0.028 |                        0.751 |                      0.028 |
| Q31 (ClickBench Q30) |                        0.127 |                      0.115 |                        0.173 |                      0.195 |                        0.177 |                      0.187 |
| Q32 (ClickBench Q31) |                        0.202 |                      0.130 |                        0.297 |                      0.217 |                        0.296 |                      0.228 |
| Q33 (ClickBench Q32) |                        0.680 |                      0.760 |                        2.155 |                      1.304 |                        2.125 |                      1.347 |
| Q34 (ClickBench Q33) |                        1.045 |                      1.015 |                        2.366 |                      1.514 |                        2.381 |                      1.586 |
| Q35 (ClickBench Q34) |                        0.842 |                      0.807 |                        2.461 |                      1.597 |                        2.464 |                      1.432 |
| Q36 (ClickBench Q35) |                        0.295 |                      0.288 |                        0.470 |                      0.918 |                        0.469 |                      0.738 |
| Q37 (ClickBench Q36) |                        0.032 |                      0.029 |                        0.032 |                      0.025 |                        0.069 |                      0.025 |
| Q38 (ClickBench Q37) |                        0.018 |                      0.019 |                        0.017 |                      0.018 |                        0.018 |                      0.017 |
| Q39 (ClickBench Q38) |                        0.023 |                      0.018 |                        0.017 |                      0.017 |                        0.017 |                      0.016 |
| Q40 (ClickBench Q39) |                        0.049 |                      0.044 |                        0.068 |                      0.047 |                        0.054 |                      0.045 |
| Q41 (ClickBench Q40) |                        0.019 |                      0.014 |                        0.014 |                      0.014 |                        0.016 |                      0.015 |
| Q42 (ClickBench Q41) |                        0.015 |                      0.013 |                        0.016 |                      0.013 |                        0.016 |                      0.012 |
| Q43 (ClickBench Q42) |                        0.013 |                      0.012 |                        0.014 |                      0.011 |                        0.013 |                      0.010 |

### Latency of Timer Execution [ms]
| Queries              |   clickhouse-1-1-1-1-1 |   clickhouse-1-1-2-1-1 |   clickhouse-1-1-2-1-2 |
|:---------------------|-----------------------:|-----------------------:|-----------------------:|
| Q1 (ClickBench Q0)   |                  16.78 |                  18.27 |                  16.32 |
| Q2 (ClickBench Q1)   |                   3.45 |                   4.10 |                   3.82 |
| Q3 (ClickBench Q2)   |                  24.39 |                  26.25 |                  53.65 |
| Q4 (ClickBench Q3)   |                  28.24 |                  57.23 |                  47.54 |
| Q5 (ClickBench Q4)   |                 289.58 |                 437.64 |                 388.56 |
| Q6 (ClickBench Q5)   |                 163.51 |                 280.15 |                 262.40 |
| Q7 (ClickBench Q6)   |                  17.62 |                  28.30 |                  16.17 |
| Q8 (ClickBench Q7)   |                  15.91 |                  24.85 |                  15.48 |
| Q9 (ClickBench Q8)   |                 272.44 |                 391.90 |                 400.10 |
| Q10 (ClickBench Q9)  |                 304.77 |                 437.50 |                 424.71 |
| Q11 (ClickBench Q10) |                  88.21 |                 102.43 |                 104.26 |
| Q12 (ClickBench Q11) |                 104.58 |                  94.95 |                 108.20 |
| Q13 (ClickBench Q12) |                 168.01 |                 377.01 |                 412.88 |
| Q14 (ClickBench Q13) |                 392.22 |                 402.11 |                 403.20 |
| Q15 (ClickBench Q14) |                 188.93 |                 330.05 |                 325.96 |
| Q16 (ClickBench Q15) |                 151.85 |                 197.13 |                 200.47 |
| Q17 (ClickBench Q16) |                 400.27 |                 821.68 |                 857.34 |
| Q18 (ClickBench Q17) |                 144.62 |                 289.83 |                 283.04 |
| Q19 (ClickBench Q18) |                 887.83 |                1669.24 |                1608.15 |
| Q20 (ClickBench Q19) |                   9.43 |                  21.99 |                   5.99 |
| Q21 (ClickBench Q20) |                 256.76 |                 401.01 |                 353.15 |
| Q22 (ClickBench Q21) |                 156.04 |                 219.43 |                 222.21 |
| Q23 (ClickBench Q22) |                 310.22 |                 664.08 |                 644.22 |
| Q24 (ClickBench Q23) |                 106.74 |                  57.22 |                  80.35 |
| Q25 (ClickBench Q24) |                  24.03 |                  28.01 |                  27.91 |
| Q26 (ClickBench Q25) |                  69.28 |                 107.36 |                 106.87 |
| Q27 (ClickBench Q26) |                  25.85 |                  25.77 |                  25.94 |
| Q28 (ClickBench Q27) |                  48.11 |                  64.38 |                  63.87 |
| Q29 (ClickBench Q28) |                 969.32 |                1543.91 |                1535.04 |
| Q30 (ClickBench Q29) |                  29.29 |                 261.04 |                 269.61 |
| Q31 (ClickBench Q30) |                 121.51 |                 188.56 |                 185.19 |
| Q32 (ClickBench Q31) |                 155.36 |                 244.81 |                 263.55 |
| Q33 (ClickBench Q32) |                 744.72 |                1823.19 |                1857.82 |
| Q34 (ClickBench Q33) |                1053.71 |                1859.38 |                1889.75 |
| Q35 (ClickBench Q34) |                 862.56 |                1894.75 |                1793.08 |
| Q36 (ClickBench Q35) |                 351.10 |                 827.42 |                 834.79 |
| Q37 (ClickBench Q36) |                  30.04 |                  27.68 |                  40.06 |
| Q38 (ClickBench Q37) |                  19.26 |                  18.13 |                  17.67 |
| Q39 (ClickBench Q38) |                  19.68 |                  16.76 |                  16.24 |
| Q40 (ClickBench Q39) |                  46.82 |                  57.09 |                  49.51 |
| Q41 (ClickBench Q40) |                  15.82 |                  13.85 |                  15.63 |
| Q42 (ClickBench Q41) |                  14.15 |                  13.79 |                  13.10 |
| Q43 (ClickBench Q42) |                  12.39 |                  12.22 |                  11.70 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| clickhouse-1-1-1-1 |       714.48 |      2.82 |          11.79 |                 31.94 |
| clickhouse-1-1-2-1 |       714.48 |      2.82 |          11.79 |                 31.94 |

### Loading phase: component data generator

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| clickhouse-1-1-1-1 |       794.90 |      1.40 |           2.60 |                  4.00 |
| clickhouse-1-1-2-1 |       794.90 |      1.40 |           2.60 |                  4.00 |

### Loading phase: component loader

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| clickhouse-1-1-1-1 |      1053.76 |      4.58 |           0.79 |                  4.00 |
| clickhouse-1-1-2-1 |      1053.76 |      4.58 |           0.79 |                  4.00 |

### Benchmarking phase: SUT deployment

| DBMS               | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|:-------------|----------:|---------------:|----------------------:|
| clickhouse-1-1-1-1 | n/a          |      8.12 |           6.21 |                 31.99 |
| clickhouse-1-1-2-1 | 764.95       |     15.22 |          14.64 |                 31.81 |

### Benchmarking phase: component benchmarker

| DBMS               | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|:-------------|----------:|---------------:|----------------------:|
| clickhouse-1-1-1-1 | n/a          |    nan    |           0.19 |                  0.19 |
| clickhouse-1-1-2-1 | 20.84        |      0.07 |           0.20 |                  0.21 |

### Missing Monitoring Metrics
* CPU Throttling Rate [s/s] for connection clickhouse-1-1-1-1 (bexhoma-metrics-clickhouse-1-1-1-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Utilization [CPUs] for connection clickhouse-1-1-1-1 (bexhoma-metrics-clickhouse-1-1-1-1-benchmarker.log, expected: phase shorter than scrape interval)
* CPU Throttling Rate [s/s] for connection clickhouse-1-1-1-1 (bexhoma-metrics-clickhouse-1-1-1-1-datagenerator.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection clickhouse-1-1-1-1 (bexhoma-metrics-clickhouse-1-1-1-1-datagenerator.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection clickhouse-1-1-1-1 (bexhoma-metrics-clickhouse-1-1-1-1-loader.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection clickhouse-1-1-1-1 (bexhoma-metrics-clickhouse-1-1-1-1-loader.log, expected: series exists only while non-zero)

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
* TEST passed: Loading phase: component data generator contains no 0 or NaN in CPU [CPUs]
* TEST passed: Loading phase: component loader contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: component benchmarker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (160 metric files)
* TEST skipped: Monitoring metrics missing (phase shorter than scrape interval; series exists only while non-zero)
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

## YCSB

This run loads 10 million records with 8 loader pods and runs workload A at a target of 65536 operations per second (`-xtb 16384 -xnbf 4`), first in one benchmarker pod and then split into 8 pods (`-nbp 1,8`) with the same 64 threads in total.

```bash
bexhoma ycsb \
  -dbms PostgreSQL \
  -sf 10 \
  -xwl a \
  -xtb 16384 \
  -xnbf 4 \
  -xnlf 4 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -nlt 64 \
  -nbp 1,8 \
  -nbt 64 \
  -m \
  -mc \
  -ms $BEXHOMA_MS \
  -rsr \
  -rss 50Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_postgresql_clients.log
```

Comparing the rows of one and of 8 benchmarker pods shows the overhead of splitting the same load into more pods.

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_ycsb_postgresql_clients_summary.md" target="_blank" rel="noopener">docs_ycsb_postgresql_clients.log</a></summary>

```markdown
## Show Summary

### Workload
YCSB SF=10
* Type: ycsb
* Duration: 833s 
* Code: 1796322075
* YCSB driver runs the experiment.
* This experiment compares run time and resource consumption of YCSB queries.
  * Workload is 'A'.
  * Number of rows to insert is 10000000.
  * Ordering of inserts is hashed.
  * Number of operations is 10000000.
  * Batch size is ''.
  * Target is based on multiples of '16384'.
  * Factors for loading are [4].
  * Factors for benchmarking are [4].
  * Status is logged every 10s.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.4.
  * System metrics are monitored by a cluster-wide installation for all components.
  * Experiment is limited to DBMS ['PostgreSQL'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database uses ephemeral storage of size 50Gi.
  * Loading is tested with [64] threads, split into [8] pods.
  * Benchmarking is tested with [64] threads, split into [1, 8] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 4 CPU and 16Gi RAM.

### Connections
* postgresql-1-1-1-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:882797
  * datadisk:23567
  * volume_size:1.8T
  * volume_used:863G
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=16', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=16GB', '-c', 'effective_cache_size=40GB', '-c', 'work_mem=512MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000']
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796322075
* postgresql-1-1-2-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:878077
  * datadisk:26993
  * volume_size:1.8T
  * volume_used:858G
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=16', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=16GB', '-c', 'effective_cache_size=40GB', '-c', 'work_mem=512MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000']
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796322075

### Ingestion
* PostgreSQL-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1796322075-76cfc466d5-s6bdl: 0

### Workflow

#### Actual

* DBMS PostgreSQL-1 - Experiment 1 Client 1: ycsb (1 pods)
* DBMS PostgreSQL-1 - Experiment 1 Client 2: ycsb (8 pods)

#### Planned

* DBMS PostgreSQL-1 - Experiment 1 Client 1: ycsb (1 pods)
* DBMS PostgreSQL-1 - Experiment 1 Client 2: ycsb (8 pods)

### Loading

#### Per Connection

| connection           |   experiment_run |   threads |   target |   pod_count |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |    SF |   Throughput [SF/h] |
|:---------------------|-----------------:|----------:|---------:|------------:|---------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|------:|--------------------:|
| postgresql-1-1-0-1-1 |             1.00 |      8.00 |  8192.00 |        8.00 |     0.00 |                         8180.47 |               152803.00 |           1250000.00 |                              1112.00 | 10.00 |              235.60 |
| postgresql-1-1-0-1-2 |             1.00 |      8.00 |  8192.00 |        8.00 |     0.00 |                         8180.57 |               152801.00 |           1250000.00 |                              1004.00 | 10.00 |              235.60 |
| postgresql-1-1-0-1-3 |             1.00 |      8.00 |  8192.00 |        8.00 |     0.00 |                         8180.36 |               152805.00 |           1250000.00 |                              1128.00 | 10.00 |              235.59 |
| postgresql-1-1-0-1-4 |             1.00 |      8.00 |  8192.00 |        8.00 |     0.00 |                         8180.20 |               152808.00 |           1250000.00 |                              1206.00 | 10.00 |              235.59 |
| postgresql-1-1-0-1-5 |             1.00 |      8.00 |  8192.00 |        8.00 |     0.00 |                         8181.06 |               152792.00 |           1250000.00 |                              1016.00 | 10.00 |              235.61 |
| postgresql-1-1-0-1-6 |             1.00 |      8.00 |  8192.00 |        8.00 |     0.00 |                         8179.99 |               152812.00 |           1250000.00 |                              1129.00 | 10.00 |              235.58 |
| postgresql-1-1-0-1-7 |             1.00 |      8.00 |  8192.00 |        8.00 |     0.00 |                         8180.57 |               152801.00 |           1250000.00 |                              1053.00 | 10.00 |              235.60 |
| postgresql-1-1-0-1-8 |             1.00 |      8.00 |  8192.00 |        8.00 |     0.00 |                         8180.52 |               152802.00 |           1250000.00 |                              1104.00 | 10.00 |              235.60 |

#### Per Run

| DBMS           |   experiment_run |   threads |   target |   pod_count |   errors |    SF |   Throughput [SF/h] |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |
|:---------------|-----------------:|----------:|---------:|------------:|---------:|------:|--------------------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|
| PostgreSQL-1-1 |             1.00 |     64.00 | 65536.00 |        8.00 |     0.00 | 10.00 |              235.58 |                        65443.74 |               152812.00 |          10000000.00 |                              1094.00 |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 |        64 |    65536 |        0 |                        65379.99 |               152952.00 |            4999845 |                             568.00 |              5000155 |                              2293.00 |
| postgresql-1-1-2-1-1 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       1 |         8 |     8192 |        0 |                         8180.25 |               152807.00 |             624989 |                             617.00 |               625011 |                             12759.00 |
| postgresql-1-1-2-1-2 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       2 |         8 |     8192 |        0 |                         8173.83 |               152927.00 |             624383 |                             597.00 |               625617 |                             13079.00 |
| postgresql-1-1-2-1-3 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       3 |         8 |     8192 |        0 |                         8170.42 |               152991.00 |             626495 |                             602.00 |               623505 |                             12711.00 |
| postgresql-1-1-2-1-4 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       4 |         8 |     8192 |        0 |                         8180.36 |               152805.00 |             625267 |                             595.00 |               624733 |                             12615.00 |
| postgresql-1-1-2-1-5 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       5 |         8 |     8192 |        0 |                         8181.11 |               152791.00 |             625584 |                             609.00 |               624416 |                             13015.00 |
| postgresql-1-1-2-1-6 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       6 |         8 |     8192 |        0 |                         8169.77 |               153003.00 |             625320 |                             619.00 |               624680 |                             12951.00 |
| postgresql-1-1-2-1-7 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       7 |         8 |     8192 |        0 |                         8179.61 |               152819.00 |             623732 |                             605.00 |               626268 |                             12783.00 |
| postgresql-1-1-2-1-8 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       8 |         8 |     8192 |        0 |                         8180.15 |               152809.00 |             624924 |                             608.00 |               625076 |                             12591.00 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 |        64 |    65536 |        0 |                        65379.99 |               152952.00 |            4999845 |                             568.00 |              5000155 |                              2293.00 |
| postgresql-1-1-2 | postgresql-1-1-2 |                1 |        2 |               1 |           8 |        64 |    65536 |        0 |                        65415.51 |               153003.00 |            5000694 |                             619.00 |              4999306 |                             13079.00 |

### Monitoring

### Loading phase: SUT deployment

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| postgresql-1-1-1-1 |       561.78 |      3.68 |          12.03 |                 16.00 |
| postgresql-1-1-2-1 |       561.78 |      3.68 |          12.03 |                 16.00 |

### Loading phase: component loader

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| postgresql-1-1-1-1 |       692.57 |      5.68 |           0.29 |                  0.29 |
| postgresql-1-1-2-1 |       692.57 |      5.68 |           0.29 |                  0.29 |

### Benchmarking phase: SUT deployment

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| postgresql-1-1-1-1 |       561.64 |      4.51 |          15.97 |                 16.00 |
| postgresql-1-1-2-1 |       571.53 |      4.66 |          15.82 |                 16.00 |

### Benchmarking phase: component benchmarker

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| postgresql-1-1-1-1 |       516.23 |      4.61 |           0.57 |                  0.57 |
| postgresql-1-1-2-1 |       584.32 |      5.27 |           0.11 |                  0.11 |

### Missing Monitoring Metrics
* CPU Throttling Rate [s/s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-loader.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-loader.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-loading.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-loading.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-2-1 (bexhoma-metrics-postgresql-1-1-2-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-2-1 (bexhoma-metrics-postgresql-1-1-2-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-2-1 (bexhoma-metrics-postgresql-1-1-2-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-2-1 (bexhoma-metrics-postgresql-1-1-2-1-benchmarking.log, expected: series exists only while non-zero)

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
* TEST passed: Loading phase: component loader contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: component benchmarker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (128 metric files)
* TEST skipped: Monitoring metrics missing (series exists only while non-zero)
* TEST passed: Loading Phase: [OVERALL].Throughput(ops/sec) contains no 0 or NaN
* TEST passed: Loading Phase: all rows inserted
* TEST passed: Execution Phase: [OVERALL].Throughput(ops/sec) contains no 0 or NaN
* TEST passed: Workflow as planned
* TEST passed: Execution Phase: contains no FAILED column
* TEST passed: Execution Phase: every pod ran its configured operations
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

## Benchbase

This run sweeps the number of terminals of one benchmarker pod (`-nbt 40,80,160,320`) without a throughput target (`-xtb 0`), so every terminal sends as fast as the SUT answers.
Benchbase loads with one pod. `-nlt` sets the number of its loader threads; the default `-nlt 0` lets Benchbase start one thread per processor it sees, so a loader pod without CPU limit uses the cores of its node. For TPC-C, a loader thread loads one warehouse at a time, so more threads than warehouses (`-sf`) have no effect.

```bash
bexhoma benchbase \
  -dbms PostgreSQL \
  -sf 16 \
  -xsd 5 \
  -xtb 0 \
  -nbp 1 \
  -nbt 40,80,160,320 \
  -m \
  -mc \
  -ms $BEXHOMA_MS \
  -lr 64Gi \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_benchbase_postgresql_clients.log
```

One row per number of terminals shows how CPU and RAM of the benchmarker grow with the terminals.

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_benchbase_postgresql_clients_summary.md" target="_blank" rel="noopener">docs_benchbase_postgresql_clients.log</a></summary>

```markdown
## Show Summary

### Workload
Benchbase Workload tpcc SF=16
* Type: benchbase
* Duration: 1693s 
* Code: 1795781193
* Benchbase runs a TPC-C experiment.
* This experiment compares run time and resource consumption of Benchbase queries in different DBMS.
  * Benchbase data is generated and loaded using several threads. Loading uses a batch size of 128 rows per INSERT.
  * Benchmark is 'tpcc'. Scaling factor is 16. Target is unlimited. Factors for benchmarking are [1]. Benchmarking runs for 5 minutes.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.12.4.
  * System metrics are monitored by a cluster-wide installation for all components.
  * Experiment is limited to DBMS ['PostgreSQL'].
  * Import is handled by 1 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database uses ephemeral storage of size 50Gi.
  * Loading is tested with [0] threads, split into [1] pods.
  * Benchmarking is tested with [40, 80, 160, 320] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Distributed DBMS uses 1 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 4 CPU and 64Gi RAM. RAM limit is 64Gi.

### Connections
* postgresql-1-1-1-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:749638
  * datadisk:4307
  * volume_size:1.8T
  * volume_used:733G
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=16', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=16GB', '-c', 'effective_cache_size=40GB', '-c', 'work_mem=512MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795781193
    * TENANT_VOL:False
* postgresql-1-1-2-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:758566
  * datadisk:13233
  * volume_size:1.8T
  * volume_used:741G
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=16', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=16GB', '-c', 'effective_cache_size=40GB', '-c', 'work_mem=512MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795781193
    * TENANT_VOL:False
* postgresql-1-1-3-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:780694
  * datadisk:35358
  * volume_size:1.8T
  * volume_used:763G
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=16', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=16GB', '-c', 'effective_cache_size=40GB', '-c', 'work_mem=512MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795781193
    * TENANT_VOL:False
* postgresql-1-1-4-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:790290
  * datadisk:44952
  * volume_size:1.8T
  * volume_used:772G
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=16', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=16GB', '-c', 'effective_cache_size=40GB', '-c', 'work_mem=512MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795781193
    * TENANT_VOL:False

### Ingestion
* PostgreSQL-1: 1 of 1 units ok

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1795781193-6f74498496-bbv97: 0

### Workflow

#### Actual

* DBMS PostgreSQL-1 - Experiment 1 Client 1: benchbase (1 pods)
* DBMS PostgreSQL-1 - Experiment 1 Client 2: benchbase (1 pods)
* DBMS PostgreSQL-1 - Experiment 1 Client 3: benchbase (1 pods)
* DBMS PostgreSQL-1 - Experiment 1 Client 4: benchbase (1 pods)

#### Planned

* DBMS PostgreSQL-1 - Experiment 1 Client 1: benchbase (1 pods)
* DBMS PostgreSQL-1 - Experiment 1 Client 2: benchbase (1 pods)
* DBMS PostgreSQL-1 - Experiment 1 Client 3: benchbase (1 pods)
* DBMS PostgreSQL-1 - Experiment 1 Client 4: benchbase (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| PostgreSQL-1-1 |                1 |   16 |       86.00 |           3.00 |            0.00 |         75.00 |            8.00 |              1 |         0 |             |                |             0 | False         |              669.77 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   threads |   target |   tenant_id |   time |   errors |   Throughput (requests/second) |   Goodput (requests/second) |   efficiency |   Latency Distribution.95th Percentile Latency (microseconds) |   Latency Distribution.Average Latency (microseconds) |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|----------:|---------:|------------:|-------:|---------:|-------------------------------:|----------------------------:|-------------:|--------------------------------------------------------------:|------------------------------------------------------:|
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 |        40 |        0 |           0 | 300.00 |       17 |                        9307.24 |                     9246.91 |         0.00 |                                                      10993.00 |                                               4294.00 |
| postgresql-1-1-2-1-1 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       1 |        80 |        0 |           0 | 300.00 |       86 |                       19152.65 |                    18959.78 |         0.00 |                                                       8239.00 |                                               4173.00 |
| postgresql-1-1-3-1-1 | postgresql-1-1-3 | postgresql-1-1-3-1 |                1 |        3 |               1 |       1 |       160 |        0 |           0 | 300.00 |       57 |                       12629.83 |                    12523.43 |         0.00 |                                                      25182.00 |                                              12652.00 |
| postgresql-1-1-4-1-1 | postgresql-1-1-4 | postgresql-1-1-4-1 |                1 |        4 |               1 |       1 |       320 |        0 |           0 | 300.00 |       29 |                        6458.27 |                     6436.10 |         0.00 |                                                     101585.00 |                                              49528.00 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   threads |   target |   tenant_id |   time |   errors |   Throughput (requests/second) |   Goodput (requests/second) |   efficiency |   Latency Distribution.95th Percentile Latency (microseconds) |   Latency Distribution.Average Latency (microseconds) |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|----------:|---------:|------------:|-------:|---------:|-------------------------------:|----------------------------:|-------------:|--------------------------------------------------------------:|------------------------------------------------------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 |        40 |        0 |           0 | 300.00 |       17 |                        9307.24 |                     9246.91 |         0.00 |                                                      10993.00 |                                               4294.00 |
| postgresql-1-1-2 | postgresql-1-1-2 |                1 |        2 |               1 |           1 |        80 |        0 |           0 | 300.00 |       86 |                       19152.65 |                    18959.78 |         0.00 |                                                       8239.00 |                                               4173.00 |
| postgresql-1-1-3 | postgresql-1-1-3 |                1 |        3 |               1 |           1 |       160 |        0 |           0 | 300.00 |       57 |                       12629.83 |                    12523.43 |         0.00 |                                                      25182.00 |                                              12652.00 |
| postgresql-1-1-4 | postgresql-1-1-4 |                1 |        4 |               1 |           1 |       320 |        0 |           0 | 300.00 |       29 |                        6458.27 |                     6436.10 |         0.00 |                                                     101585.00 |                                              49528.00 |

### Monitoring

### Loading phase: SUT deployment

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| postgresql-1-1-1-1 |       139.61 |      3.23 |           2.05 |                  3.69 |
| postgresql-1-1-2-1 |       139.61 |      3.23 |           2.05 |                  3.69 |
| postgresql-1-1-3-1 |       139.61 |      3.23 |           2.05 |                  3.69 |
| postgresql-1-1-4-1 |       139.61 |      3.23 |           2.05 |                  3.69 |

### Loading phase: component loader

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| postgresql-1-1-1-1 |       773.64 |     15.30 |           0.25 |                  0.25 |
| postgresql-1-1-2-1 |       773.64 |     15.30 |           0.25 |                  0.25 |
| postgresql-1-1-3-1 |       773.64 |     15.30 |           0.25 |                  0.25 |
| postgresql-1-1-4-1 |       773.64 |     15.30 |           0.25 |                  0.25 |

### Benchmarking phase: SUT deployment

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| postgresql-1-1-1-1 |      2823.29 |     11.05 |           4.67 |                  8.42 |
| postgresql-1-1-2-1 |      5902.41 |     20.77 |          10.89 |                 19.54 |
| postgresql-1-1-3-1 |      4695.97 |     21.92 |          15.97 |                 27.66 |
| postgresql-1-1-4-1 |      2889.85 |     11.77 |          19.93 |                 33.35 |

### Benchmarking phase: component benchmarker

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| postgresql-1-1-1-1 |      2153.00 |      8.49 |           0.83 |                  0.83 |
| postgresql-1-1-2-1 |      2601.04 |      9.64 |           0.90 |                  0.90 |
| postgresql-1-1-3-1 |      2506.18 |     10.98 |           1.28 |                  1.28 |
| postgresql-1-1-4-1 |      1734.06 |      7.44 |           1.66 |                  1.66 |

### Missing Monitoring Metrics
* CPU Throttling Rate [s/s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-loader.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-loader.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-loading.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-loading.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-2-1 (bexhoma-metrics-postgresql-1-1-2-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-2-1 (bexhoma-metrics-postgresql-1-1-2-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-2-1 (bexhoma-metrics-postgresql-1-1-2-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-2-1 (bexhoma-metrics-postgresql-1-1-2-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-3-1 (bexhoma-metrics-postgresql-1-1-3-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-3-1 (bexhoma-metrics-postgresql-1-1-3-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-3-1 (bexhoma-metrics-postgresql-1-1-3-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-3-1 (bexhoma-metrics-postgresql-1-1-3-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-4-1 (bexhoma-metrics-postgresql-1-1-4-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-4-1 (bexhoma-metrics-postgresql-1-1-4-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-4-1 (bexhoma-metrics-postgresql-1-1-4-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-4-1 (bexhoma-metrics-postgresql-1-1-4-1-benchmarking.log, expected: series exists only while non-zero)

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
* TEST passed: Loading phase: component loader contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: component benchmarker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST skipped: Monitoring metrics missing (series exists only while non-zero)
* TEST passed: Throughput (requests/second) contains no 0 or NaN
* TEST skipped: efficiency (not computed: needs key-and-think time (-xkey) and the tpcc benchmark)
* TEST passed: Workflow as planned
* TEST passed: Every pod ran for the configured time
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

## HammerDB

This run builds 48 warehouses with 16 virtual users (`-nlt 16`) and sweeps the number of virtual users of one benchmarker pod (`-nbt 8,16,32,64`).

```bash
bexhoma hammerdb \
  -dbms PostgreSQL \
  -sf 48 \
  -xsd 5 \
  -nlt 16 \
  -nbp 1 \
  -nbt 8,16,32,64 \
  -m \
  -mc \
  -ms $BEXHOMA_MS \
  -lr 64Gi \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_hammerdb_postgresql_clients.log
```

One row per number of virtual users shows how CPU and RAM of the benchmarker grow with the virtual users.

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_hammerdb_postgresql_clients_summary.md" target="_blank" rel="noopener">docs_hammerdb_postgresql_clients.log</a></summary>

```markdown
## Show Summary

### Workload
HammerDB Workload SF=48 (warehouses for TPC-C)
* Type: hammerdb
* Duration: 2133s 
* Code: 1795773776
* HammerDB runs the benchmark.
* This experiment compares run time and resource consumption of TPC-C queries in different DBMS.
  * TPC-C data is generated and loaded using several threads.
  * Scaling factor (i.e., number of warehouses) is 48. Benchmarking runs for 5 minutes. Ramp-up period is 2 minutes before measurements begin.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.12.4.
  * System metrics are monitored by a cluster-wide installation for all components.
  * Experiment is limited to DBMS ['PostgreSQL'].
  * Import is handled by 1 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database uses ephemeral storage of size 50Gi.
  * Loading is tested with [16] threads, split into [1] pods.
  * Benchmarking is tested with [8, 16, 32, 64] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * SUT requests 4 CPU and 64Gi RAM. RAM limit is 64Gi.

### Connections
* postgresql-1-1-1-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:797112
  * datadisk:9726
  * volume_size:1.8T
  * volume_used:779G
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=16', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=16GB', '-c', 'effective_cache_size=40GB', '-c', 'work_mem=512MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795773776
* postgresql-1-1-2-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:810848
  * datadisk:20681
  * volume_size:1.8T
  * volume_used:792G
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=16', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=16GB', '-c', 'effective_cache_size=40GB', '-c', 'work_mem=512MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795773776
* postgresql-1-1-3-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:784656
  * datadisk:39346
  * volume_size:1.8T
  * volume_used:767G
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=16', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=16GB', '-c', 'effective_cache_size=40GB', '-c', 'work_mem=512MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795773776
* postgresql-1-1-4-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:796413
  * datadisk:51101
  * volume_size:1.8T
  * volume_used:778G
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=16', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=16GB', '-c', 'effective_cache_size=40GB', '-c', 'work_mem=512MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795773776

### Ingestion
* PostgreSQL-1: 1 of 1 units ok

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1795773776-8696d64877-fmppc: 0

### Workflow

#### Actual

* DBMS PostgreSQL-1 - Experiment 1 Client 1: hammerdb (1 pods)
* DBMS PostgreSQL-1 - Experiment 1 Client 2: hammerdb (1 pods)
* DBMS PostgreSQL-1 - Experiment 1 Client 3: hammerdb (1 pods)
* DBMS PostgreSQL-1 - Experiment 1 Client 4: hammerdb (1 pods)

#### Planned

* DBMS PostgreSQL-1 - Experiment 1 Client 1: hammerdb (1 pods)
* DBMS PostgreSQL-1 - Experiment 1 Client 2: hammerdb (1 pods)
* DBMS PostgreSQL-1 - Experiment 1 Client 3: hammerdb (1 pods)
* DBMS PostgreSQL-1 - Experiment 1 Client 4: hammerdb (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| PostgreSQL-1-1 |                1 |   48 |       94.00 |           3.00 |            0.00 |         69.00 |           22.00 |              1 |        16 |             | None           |             0 | False         |             1838.30 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   threads |   NOPM |     TPM |   efficiency |   duration |   errors |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|----------:|-------:|--------:|-------------:|-----------:|---------:|
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 |         8 | 220788 |  508159 |         0.00 |          5 |        0 |
| postgresql-1-1-2-1-1 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       1 |        16 | 310297 |  714233 |         0.00 |          5 |        0 |
| postgresql-1-1-3-1-1 | postgresql-1-1-3 | postgresql-1-1-3-1 |                1 |        3 |               1 |       1 |        32 | 582847 | 1340864 |         0.00 |          5 |        0 |
| postgresql-1-1-4-1-1 | postgresql-1-1-4 | postgresql-1-1-4-1 |                1 |        4 |               1 |       1 |        64 | 301479 |  693455 |         0.00 |          5 |        0 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   threads |   efficiency |      NOPM |        TPM |   duration |   errors |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|----------:|-------------:|----------:|-----------:|-----------:|---------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 |         8 |         0.00 | 220788.00 |  508159.00 |          5 |        0 |
| postgresql-1-1-2 | postgresql-1-1-2 |                1 |        2 |               1 |           1 |        16 |         0.00 | 310297.00 |  714233.00 |          5 |        0 |
| postgresql-1-1-3 | postgresql-1-1-3 |                1 |        3 |               1 |           1 |        32 |         0.00 | 582847.00 | 1340864.00 |          5 |        0 |
| postgresql-1-1-4 | postgresql-1-1-4 |                1 |        4 |               1 |           1 |        64 |         0.00 | 301479.00 |  693455.00 |          5 |        0 |

### Monitoring

### Loading phase: SUT deployment

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| postgresql-1-1-1-1 |       142.72 |      3.44 |           4.27 |                  6.16 |
| postgresql-1-1-2-1 |       142.72 |      3.44 |           4.27 |                  6.16 |
| postgresql-1-1-3-1 |       142.72 |      3.44 |           4.27 |                  6.16 |
| postgresql-1-1-4-1 |       142.72 |      3.44 |           4.27 |                  6.16 |

### Loading phase: component loader

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| postgresql-1-1-1-1 |       665.93 |     12.96 |           0.16 |                  0.16 |
| postgresql-1-1-2-1 |       665.93 |     12.96 |           0.16 |                  0.16 |
| postgresql-1-1-3-1 |       665.93 |     12.96 |           0.16 |                  0.16 |
| postgresql-1-1-4-1 |       665.93 |     12.96 |           0.16 |                  0.16 |

### Benchmarking phase: SUT deployment

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| postgresql-1-1-1-1 |      1321.69 |      3.75 |           7.59 |                 14.80 |
| postgresql-1-1-2-1 |      1949.54 |      5.36 |          12.02 |                 23.04 |
| postgresql-1-1-3-1 |      5794.00 |     15.66 |          18.49 |                 36.08 |
| postgresql-1-1-4-1 |     22437.24 |     55.66 |          20.82 |                 43.46 |

### Benchmarking phase: component benchmarker

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| postgresql-1-1-1-1 |       326.27 |      1.23 |           0.05 |                  0.05 |
| postgresql-1-1-2-1 |       654.02 |      1.98 |           0.08 |                  0.08 |
| postgresql-1-1-3-1 |       944.01 |      2.63 |           0.14 |                  0.14 |
| postgresql-1-1-4-1 |       797.25 |      1.95 |           0.25 |                  0.25 |

### Missing Monitoring Metrics
* CPU Throttling Rate [s/s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-loader.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-loader.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-loading.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-1-1 (bexhoma-metrics-postgresql-1-1-1-1-loading.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-2-1 (bexhoma-metrics-postgresql-1-1-2-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-2-1 (bexhoma-metrics-postgresql-1-1-2-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-2-1 (bexhoma-metrics-postgresql-1-1-2-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-2-1 (bexhoma-metrics-postgresql-1-1-2-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-3-1 (bexhoma-metrics-postgresql-1-1-3-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-3-1 (bexhoma-metrics-postgresql-1-1-3-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-3-1 (bexhoma-metrics-postgresql-1-1-3-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-3-1 (bexhoma-metrics-postgresql-1-1-3-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-4-1 (bexhoma-metrics-postgresql-1-1-4-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-4-1 (bexhoma-metrics-postgresql-1-1-4-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection postgresql-1-1-4-1 (bexhoma-metrics-postgresql-1-1-4-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection postgresql-1-1-4-1 (bexhoma-metrics-postgresql-1-1-4-1-benchmarking.log, expected: series exists only while non-zero)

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
* TEST passed: Loading phase: component loader contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: component benchmarker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST skipped: Monitoring metrics missing (series exists only while non-zero)
* TEST passed: NOPM contains no 0 or NaN
* TEST skipped: efficiency (not computed: needs key-and-think time (-xkey))
* TEST passed: Workflow as planned
* TEST passed: No virtual user FINISHED FAILED
* TEST passed: Every pod ran for the configured time
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>
