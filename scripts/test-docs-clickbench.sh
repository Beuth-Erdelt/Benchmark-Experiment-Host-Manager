#!/bin/bash
# Generates documentation summaries for ClickBench experiments.
#
# Runs a parameterised sequence of bexhoma experiments, waits for each to
# complete, writes logs, and extracts summaries into separate files.
#
# Every run uses the resources of upstream ClickBench's reference machine
# (c6a.4xlarge: 16 vCPU, 32 GiB RAM) and the settings upstream derives from them.
# Exceptions: MariaDBCS and MonetDB get 128 GiB RAM, at 32 GiB they are OOMKilled
# (MariaDBCS at ClickBench Q18, MonetDB at ClickBench Q29).
# Each query runs once (-xqr 1, upstream: 3), ClickHouse three times (-xqr 3) to show the hot run:
# the runs illustrate, they do not compare.
# The runs of the data sources (-xsrc) use 10M rows, two repetitions and persistent volumes. They need an
# object store in cluster.config (object_stores).
# CedarDB runs ClickBench in test-docs-cedardb.sh (results are kept internal).
#
# Author: Patrick K. Erdelt
# Copyright (C) 2026 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.


source ./scripts/testfunctions.sh




###########################################
############### ClickBench ################
###########################################


#### ClickBench ClickHouse (Example-ClickBench.md)
# -dbms ClickHouse              DBMS under test
# -xqr 3                        each query runs three times (as upstream)
# -nlp 4                        4 loading pods in parallel, each loads its quarter of the rows
# -xbatch 10000000              load in commands of 10M rows, each committed on its own (the same for all DBMS)
# -xdt                          also measure data transfer volume per query
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -t 1800                       query timeout in seconds
# -lc 16                        CPU limit for the SUT container
# -lr 32Gi                      RAM limit for the SUT container (upstream: 32 GiB)
# -rc 16                        CPU requested for the SUT container (upstream: 16 vCPU)
# -rr 32Gi                      RAM requested for the SUT container
# -rss 100Gi                    size of the persistent volume claim
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
bexhoma clickbench \
  -dbms ClickHouse \
  -xqr 3 \
  -nlp 4 \
  -xbatch 10000000 \
  -xdt \
  -ms $BEXHOMA_MS \
  -t 1800 \
  -lc 16 \
  -lr 32Gi \
  -rc 16 \
  -rr 32Gi \
  -rss 100Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_clickbench_clickhouse.log

report_result $? "ClickBench ClickHouse"


#### ClickBench MonetDB (Example-ClickBench.md)
# -dbms MonetDB                 DBMS under test
# -xqr 1                        each query runs once (upstream: 3)
# -nlp 4                        4 loading pods in parallel, each loads its quarter of the rows
# -xbatch 10000000              load in commands of 10M rows, each committed on its own (the same for all DBMS)
# -xdt                          also measure data transfer volume per query
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -t 1800                       query timeout in seconds
# -lc 16                        CPU limit for the SUT container
# -lr 128Gi                     RAM limit for the SUT container (upstream: 32 GiB; OOMKilled at Q29 with that)
# -rc 16                        CPU requested for the SUT container (upstream: 16 vCPU)
# -rr 128Gi                     RAM requested for the SUT container
# -rss 150Gi                    size of the persistent volume claim
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
bexhoma clickbench \
  -dbms MonetDB \
  -xqr 1 \
  -nlp 4 \
  -xbatch 10000000 \
  -xdt \
  -ms $BEXHOMA_MS \
  -t 1800 \
  -lc 16 \
  -lr 128Gi \
  -rc 16 \
  -rr 128Gi \
  -rss 150Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_clickbench_monetdb.log

report_result $? "ClickBench MonetDB"


#### ClickBench MariaDB ColumnStore (Example-ClickBench.md)
# -dbms MariaDBCS               DBMS under test
# -xqr 1                        each query runs once (upstream: 3)
# -nlp 4                        4 loading pods in parallel, each loads its quarter of the rows
# -xbatch 10000000              load in commands of 10M rows, each committed on its own (the same for all DBMS)
# -xdt                          also measure data transfer volume per query
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -t 1800                       query timeout in seconds
# -lc 16                        CPU limit for the SUT container
# -lr 128Gi                     RAM limit for the SUT container (upstream: 32 GiB; OOMKilled at Q18 with that)
# -rc 16                        CPU requested for the SUT container (upstream: 16 vCPU)
# -rr 128Gi                     RAM requested for the SUT container
# -rss 100Gi                    size of the persistent volume claim
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
bexhoma clickbench \
  -dbms MariaDBCS \
  -xqr 1 \
  -nlp 4 \
  -xbatch 10000000 \
  -xdt \
  -ms $BEXHOMA_MS \
  -t 1800 \
  -lc 16 \
  -lr 128Gi \
  -rc 16 \
  -rr 128Gi \
  -rss 100Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_clickbench_mariadbcs.log

report_result $? "ClickBench MariaDBCS"


#### ClickBench StarRocks (Example-ClickBench.md)
# -dbms StarRocks               DBMS under test
# -xqr 1                        each query runs once (upstream: 3)
# -nlp 4                        4 loading pods in parallel, each loads its quarter of the rows
# -xbatch 10000000              load in commands of 10M rows, each committed on its own (the same for all DBMS)
# -xdt                          also measure data transfer volume per query
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -t 1800                       query timeout in seconds
# -lc 16                        CPU limit for the SUT container
# -lr 32Gi                      RAM limit for the SUT container (upstream: 32 GiB)
# -rc 16                        CPU requested for the SUT container (upstream: 16 vCPU)
# -rr 32Gi                      RAM requested for the SUT container
# -rss 100Gi                    size of the persistent volume claim
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
bexhoma clickbench \
  -dbms StarRocks \
  -xqr 1 \
  -nlp 4 \
  -xbatch 10000000 \
  -xdt \
  -ms $BEXHOMA_MS \
  -t 1800 \
  -lc 16 \
  -lr 32Gi \
  -rc 16 \
  -rr 32Gi \
  -rss 100Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_clickbench_starrocks.log

report_result $? "ClickBench StarRocks"


#### ClickBench StarRocksCluster (Example-ClickBench.md)
# -dbms StarRocksCluster        DBMS under test: one frontend and -nw backends
# -xqr 1                        each query runs once (upstream: 3)
# -nlp 4                        4 loading pods in parallel, each loads its quarter of the rows
# -nw 3                         number of backends (workers); each tablet has 3 copies (default of StarRocks)
# -xbatch 10000000              load in commands of 10M rows, each committed on its own (the same for all DBMS)
# -xdt                          also measure data transfer volume per query
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -t 1800                       query timeout in seconds
# -lc 16                        CPU limit for the SUT container and each backend
# -lr 32Gi                      RAM limit for the SUT container and each backend (upstream: 32 GiB)
# -rc 16                        CPU requested for the SUT container and each backend (upstream: 16 vCPU)
# -rr 32Gi                      RAM requested for the SUT container and each backend
# -rss 100Gi                    size of the persistent volume claim of each backend
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -rnw $BEXHOMA_NODES_WORKER    schedule frontend and backends on these nodes, one pod per node
# -ks no                        remove the SUT at the end
bexhoma clickbench \
  -dbms StarRocksCluster \
  -xqr 1 \
  -nlp 4 \
  -nw 3 \
  -xbatch 10000000 \
  -xdt \
  -ms $BEXHOMA_MS \
  -t 1800 \
  -lc 16 \
  -lr 32Gi \
  -rc 16 \
  -rr 32Gi \
  -rss 100Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_clickbench_starrockscluster.log

report_result $? "ClickBench StarRocksCluster"


#### ClickBench Doris (Example-ClickBench.md)
# -dbms Doris                   DBMS under test
# -xqr 1                        each query runs once (upstream: 3)
# -nlp 4                        4 loading pods in parallel, each loads its quarter of the rows
# -xbatch 10000000              load in commands of 10M rows, each committed on its own (the same for all DBMS)
# -xdt                          also measure data transfer volume per query
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -t 1800                       query timeout in seconds
# -lc 16                        CPU limit for the SUT container
# -lr 32Gi                      RAM limit for the SUT container (upstream: 32 GiB)
# -rc 16                        CPU requested for the SUT container (upstream: 16 vCPU)
# -rr 32Gi                      RAM requested for the SUT container
# -rss 100Gi                    size of the persistent volume claim
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
bexhoma clickbench \
  -dbms Doris \
  -xqr 1 \
  -nlp 4 \
  -xbatch 10000000 \
  -xdt \
  -ms $BEXHOMA_MS \
  -t 1800 \
  -lc 16 \
  -lr 32Gi \
  -rc 16 \
  -rr 32Gi \
  -rss 100Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_clickbench_doris.log

report_result $? "ClickBench Doris"


#### ClickBench DorisCluster (Example-ClickBench.md)
# -dbms DorisCluster            DBMS under test: one frontend and -nw backends
# -xqr 1                        each query runs once (upstream: 3)
# -nlp 4                        4 loading pods in parallel, each loads its quarter of the rows
# -nw 3                         number of backends (workers); each tablet has 3 copies (default of Doris)
# -xbatch 10000000              load in commands of 10M rows, each committed on its own (the same for all DBMS)
# -xdt                          also measure data transfer volume per query
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -t 1800                       query timeout in seconds
# -lc 16                        CPU limit for the SUT container and each backend
# -lr 32Gi                      RAM limit for the SUT container and each backend (upstream: 32 GiB)
# -rc 16                        CPU requested for the SUT container and each backend (upstream: 16 vCPU)
# -rr 32Gi                      RAM requested for the SUT container and each backend
# -rss 100Gi                    size of the persistent volume claim of each backend
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -rnw $BEXHOMA_NODES_WORKER    schedule frontend and backends on these nodes, one pod per node
# -ks no                        remove the SUT at the end
bexhoma clickbench \
  -dbms DorisCluster \
  -xqr 1 \
  -nlp 4 \
  -nw 3 \
  -xbatch 10000000 \
  -xdt \
  -ms $BEXHOMA_MS \
  -t 1800 \
  -lc 16 \
  -lr 32Gi \
  -rc 16 \
  -rr 32Gi \
  -rss 100Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_clickbench_doriscluster.log

report_result $? "ClickBench DorisCluster"


#### ClickBench PgDuckDB (Example-ClickBench.md)
# -dbms PgDuckDB                DBMS under test
# -xqr 1                        each query runs once (upstream: 3)
# -nlp 4                        4 loading pods in parallel, each loads its quarter of the rows
# -xis                          VACUUM ANALYZE after data load (as upstream)
# -xbatch 10000000              load in commands of 10M rows, each committed on its own (the same for all DBMS)
# -xdt                          also measure data transfer volume per query
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -t 1800                       query timeout in seconds
# -lc 16                        CPU limit for the SUT container
# -lr 32Gi                      RAM limit for the SUT container (upstream: 32 GiB)
# -rc 16                        CPU requested for the SUT container (upstream: 16 vCPU)
# -rr 32Gi                      RAM requested for the SUT container
# -rss 200Gi                    size of the persistent volume claim
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
# --set deployment[bexhoma-deployment-pg-duck].container[dbms].duckdb.force_execution=on queries run in DuckDB's engine (as upstream)
# --set deployment[bexhoma-deployment-pg-duck].container[dbms].duckdb.max_memory=8GB DuckDB memory, a quarter of the RAM (as upstream)
# --set deployment[bexhoma-deployment-pg-duck].container[dbms].shared_buffers=8GB a quarter of the RAM (as upstream)
# --set deployment[bexhoma-deployment-pg-duck].container[dbms].effective_cache_size=24GB three quarters of the RAM (as upstream)
# --set deployment[bexhoma-deployment-pg-duck].container[dbms].max_worker_processes=31 threads + 15 (as upstream)
# --set deployment[bexhoma-deployment-pg-duck].container[dbms].max_parallel_workers=16 threads (as upstream)
# --set deployment[bexhoma-deployment-pg-duck].container[dbms].max_parallel_workers_per_gather=8 threads / 2 (as upstream)
# --set deployment[bexhoma-deployment-pg-duck].container[dbms].max_parallel_maintenance_workers=8 threads / 2 (as upstream)
# --set deployment[bexhoma-deployment-pg-duck].container[dbms].work_mem=64MB per-operation sort/hash memory (as upstream)
bexhoma clickbench \
  -dbms PgDuckDB \
  -xqr 1 \
  -nlp 4 \
  -xis \
  -xbatch 10000000 \
  -xdt \
  -ms $BEXHOMA_MS \
  -t 1800 \
  -lc 16 \
  -lr 32Gi \
  -rc 16 \
  -rr 32Gi \
  -rss 200Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].duckdb.force_execution=on \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].duckdb.max_memory=8GB \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].shared_buffers=8GB \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].effective_cache_size=24GB \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].max_worker_processes=31 \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].max_parallel_workers=16 \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].max_parallel_workers_per_gather=8 \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].max_parallel_maintenance_workers=8 \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].work_mem=64MB \
  run &>$LOG_DIR/docs_clickbench_pgduckdb.log

report_result $? "ClickBench PgDuckDB"


#### ClickBench PostgreSQL (Example-ClickBench.md), row-store baseline
# -dbms PostgreSQL              DBMS under test
# -xqr 1                        each query runs once (upstream: 3)
# -nlp 4                        4 loading pods in parallel, each loads its quarter of the rows
# -xis                          VACUUM ANALYZE after data load (as upstream)
# -xbatch 10000000              load in commands of 10M rows, each committed on its own (the same for all DBMS)
# -xdt                          also measure data transfer volume per query
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -t 1800                       query timeout in seconds
# -lc 16                        CPU limit for the SUT container
# -lr 32Gi                      RAM limit for the SUT container (upstream: 32 GiB)
# -rc 16                        CPU requested for the SUT container (upstream: 16 vCPU)
# -rr 32Gi                      RAM requested for the SUT container
# -rss 200Gi                    size of the persistent volume claim
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
# --set deployment[bexhoma-deployment-postgres].container[dbms].shared_buffers=8GB a quarter of the RAM (as upstream)
# --set deployment[bexhoma-deployment-postgres].container[dbms].effective_cache_size=24GB three quarters of the RAM (as upstream)
# --set deployment[bexhoma-deployment-postgres].container[dbms].max_worker_processes=31 threads + 15 (as upstream)
# --set deployment[bexhoma-deployment-postgres].container[dbms].max_parallel_workers=16 threads (as upstream)
# --set deployment[bexhoma-deployment-postgres].container[dbms].max_parallel_workers_per_gather=8 threads / 2 (as upstream)
# --set deployment[bexhoma-deployment-postgres].container[dbms].max_parallel_maintenance_workers=8 threads / 2 (as upstream)
# --set deployment[bexhoma-deployment-postgres].container[dbms].work_mem=64MB per-operation sort/hash memory (as upstream)
bexhoma clickbench \
  -dbms PostgreSQL \
  -xqr 1 \
  -nlp 4 \
  -xis \
  -xbatch 10000000 \
  -xdt \
  -ms $BEXHOMA_MS \
  -t 1800 \
  -lc 16 \
  -lr 32Gi \
  -rc 16 \
  -rr 32Gi \
  -rss 200Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  --set deployment[bexhoma-deployment-postgres].container[dbms].shared_buffers=8GB \
  --set deployment[bexhoma-deployment-postgres].container[dbms].effective_cache_size=24GB \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_worker_processes=31 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_parallel_workers=16 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_parallel_workers_per_gather=8 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_parallel_maintenance_workers=8 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].work_mem=64MB \
  run &>$LOG_DIR/docs_clickbench_postgresql.log

report_result $? "ClickBench PostgreSQL"


#### ClickBench PgDuckDB, data sources (Example-ClickBench.md)
# -dbms PgDuckDB                DBMS under test
# -xsrc table,parquet,parquet-s3 one configuration per source: loaded table, Parquet file on the volume of the SUT, Parquet file in its bucket
# -xrows 10000000               the first 10M rows of hits
# -xqr 3                        each query runs three times (as upstream)
# -nlp 4                        4 loading pods in parallel for the table; one pod provides the Parquet file
# -xbatch 10000000              load in commands of 10M rows, each committed on its own (the same for all DBMS)
# -xis                          VACUUM ANALYZE after data load (as upstream), no effect on the Parquet file
# -nc 2                         run twice; the second repetition reuses volume and bucket
# -m                            monitor the SUT
# -ma                           application metrics of the DBMS
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -mse 1                        one SUT at a time
# -t 1800                       query timeout in seconds
# -lc 16                        CPU limit for the SUT container
# -lr 32Gi                      RAM limit for the SUT container (upstream: 32 GiB)
# -rc 16                        CPU requested for the SUT container (upstream: 16 vCPU)
# -rr 32Gi                      RAM requested for the SUT container
# -rst $BEXHOMA_STORAGE_CLASS   storage class of the persistent volume claim
# -rss 50Gi                     size of the persistent volume claim
# -rsr                          start with new volumes and buckets
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
# --set deployment[bexhoma-deployment-pg-duck].container[dbms].duckdb.force_execution=on queries run in DuckDB's engine (as upstream)
# --set deployment[bexhoma-deployment-pg-duck].container[dbms].duckdb.max_memory=8GB DuckDB memory, a quarter of the RAM (as upstream)
# --set deployment[bexhoma-deployment-pg-duck].container[dbms].shared_buffers=8GB a quarter of the RAM (as upstream)
# --set deployment[bexhoma-deployment-pg-duck].container[dbms].effective_cache_size=24GB three quarters of the RAM (as upstream)
# --set deployment[bexhoma-deployment-pg-duck].container[dbms].max_worker_processes=31 threads + 15 (as upstream)
# --set deployment[bexhoma-deployment-pg-duck].container[dbms].max_parallel_workers=16 threads (as upstream)
# --set deployment[bexhoma-deployment-pg-duck].container[dbms].max_parallel_workers_per_gather=8 threads / 2 (as upstream)
# --set deployment[bexhoma-deployment-pg-duck].container[dbms].max_parallel_maintenance_workers=8 threads / 2 (as upstream)
# --set deployment[bexhoma-deployment-pg-duck].container[dbms].work_mem=64MB per-operation sort/hash memory (as upstream)
bexhoma clickbench \
  -dbms PgDuckDB \
  -xsrc table,parquet,parquet-s3 \
  -xrows 10000000 \
  -xqr 3 \
  -nlp 4 \
  -xbatch 10000000 \
  -xis \
  -nc 2 \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -mse 1 \
  -t 1800 \
  -lc 16 \
  -lr 32Gi \
  -rc 16 \
  -rr 32Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rss 50Gi \
  -rsr \
  -rnn $BEXHOMA_NODE_SUT \
  -rnl $BEXHOMA_NODE_LOAD \
  -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].duckdb.force_execution=on \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].duckdb.max_memory=8GB \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].shared_buffers=8GB \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].effective_cache_size=24GB \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].max_worker_processes=31 \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].max_parallel_workers=16 \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].max_parallel_workers_per_gather=8 \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].max_parallel_maintenance_workers=8 \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].work_mem=64MB \
  run &>$LOG_DIR/docs_clickbench_pgduckdb_sources.log

report_result $? "ClickBench PgDuckDB, data sources"


#### ClickBench ClickHouse, data sources (Example-ClickBench.md)
# -dbms ClickHouse              DBMS under test
# -xsrc table,parquet-s3        one configuration per source: loaded table, Parquet file in its bucket
# -xrows 10000000               the first 10M rows of hits
# -xqr 3                        each query runs three times (as upstream)
# -nlp 4                        4 loading pods in parallel for the table; one pod provides the Parquet file
# -xbatch 10000000              load in commands of 10M rows, each committed on its own (the same for all DBMS)
# -nc 2                         run twice; the second repetition reuses volume and bucket
# -m                            monitor the SUT
# -ma                           application metrics of the DBMS
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -mse 1                        one SUT at a time
# -t 1800                       query timeout in seconds
# -lc 16                        CPU limit for the SUT container
# -lr 32Gi                      RAM limit for the SUT container (upstream: 32 GiB)
# -rc 16                        CPU requested for the SUT container (upstream: 16 vCPU)
# -rr 32Gi                      RAM requested for the SUT container
# -rst $BEXHOMA_STORAGE_CLASS   storage class of the persistent volume claim
# -rss 50Gi                     size of the persistent volume claim
# -rsr                          start with new volumes and buckets
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
bexhoma clickbench \
  -dbms ClickHouse \
  -xsrc table,parquet-s3 \
  -xrows 10000000 \
  -xqr 3 \
  -nlp 4 \
  -xbatch 10000000 \
  -nc 2 \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -mse 1 \
  -t 1800 \
  -lc 16 \
  -lr 32Gi \
  -rc 16 \
  -rr 32Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rss 50Gi \
  -rsr \
  -rnn $BEXHOMA_NODE_SUT \
  -rnl $BEXHOMA_NODE_LOAD \
  -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_clickbench_clickhouse_sources.log

report_result $? "ClickBench ClickHouse, data sources"


#### ClickBench StarRocks, data sources (Example-ClickBench.md)
# -dbms StarRocks               DBMS under test
# -xsrc table,parquet-s3        one configuration per source: loaded table, Parquet file in its bucket
# -xrows 10000000               the first 10M rows of hits
# -xqr 3                        each query runs three times (as upstream)
# -nlp 4                        4 loading pods in parallel for the table; one pod provides the Parquet file
# -xbatch 10000000              load in commands of 10M rows, each committed on its own (the same for all DBMS)
# -nc 2                         run twice; the second repetition reuses volume and bucket
# -m                            monitor the SUT
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -mse 1                        one SUT at a time
# -t 1800                       query timeout in seconds
# -lc 16                        CPU limit for the SUT container
# -lr 32Gi                      RAM limit for the SUT container (upstream: 32 GiB)
# -rc 16                        CPU requested for the SUT container (upstream: 16 vCPU)
# -rr 32Gi                      RAM requested for the SUT container
# -rst $BEXHOMA_STORAGE_CLASS   storage class of the persistent volume claim
# -rss 50Gi                     size of the persistent volume claim
# -rsr                          start with new volumes and buckets
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
# without -ma: some S3 metrics of StarRocks are missing with -xsrc parquet-s3 (#1153)
bexhoma clickbench \
  -dbms StarRocks \
  -xsrc table,parquet-s3 \
  -xrows 10000000 \
  -xqr 3 \
  -nlp 4 \
  -xbatch 10000000 \
  -nc 2 \
  -m \
  -ms $BEXHOMA_MS \
  -mse 1 \
  -t 1800 \
  -lc 16 \
  -lr 32Gi \
  -rc 16 \
  -rr 32Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rss 50Gi \
  -rsr \
  -rnn $BEXHOMA_NODE_SUT \
  -rnl $BEXHOMA_NODE_LOAD \
  -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_clickbench_starrocks_sources.log

report_result $? "ClickBench StarRocks, data sources"


###########################################
############## Clean Folder ###############
###########################################


report_total
clean_logs
