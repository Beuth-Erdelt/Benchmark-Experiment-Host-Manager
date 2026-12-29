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
