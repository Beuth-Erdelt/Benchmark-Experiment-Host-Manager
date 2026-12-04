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
# -xdt                          also measure data transfer volume per query
# -xqr 3                        each query runs three times (as upstream)
# -xbatch 10000000              load in commands of 10M rows, each committed on its own (the same for all DBMS)
# -nlp 4                       4 loading pods in parallel, each loads its quarter of the rows
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -t 1800                       query timeout in seconds
# -rc 16                        CPU requested for the SUT container (upstream: 16 vCPU)
# -lc 16                        CPU limit for the SUT container
# -lr 32Gi                      RAM limit for the SUT container (upstream: 32 GiB)
# -rr 32Gi                      RAM requested for the SUT container
# -rss 100Gi                    size of the persistent volume claim
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
bexhoma clickbench \
  -dbms ClickHouse \
  -xdt \
  -xqr 3 \
  -xbatch 10000000 \
  -nlp 4 \
  -ms $BEXHOMA_MS \
  -t 1800 \
  -rc 16 \
  -lc 16 \
  -lr 32Gi \
  -rr 32Gi \
  -rss 100Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_clickbench_clickhouse.log

report_result $? "ClickBench ClickHouse"


#### ClickBench MonetDB (Example-ClickBench.md)
# -dbms MonetDB                 DBMS under test
# -xdt                          also measure data transfer volume per query
# -xqr 1                        each query runs once (upstream: 3)
# -xbatch 10000000              load in commands of 10M rows, each committed on its own (the same for all DBMS)
# -nlp 4                       4 loading pods in parallel, each loads its quarter of the rows
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -t 1800                       query timeout in seconds
# -rc 16                        CPU requested for the SUT container (upstream: 16 vCPU)
# -lc 16                        CPU limit for the SUT container
# -lr 128Gi                     RAM limit for the SUT container (upstream: 32 GiB; OOMKilled at Q29 with that)
# -rr 128Gi                     RAM requested for the SUT container
# -rss 150Gi                    size of the persistent volume claim
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
bexhoma clickbench \
  -dbms MonetDB \
  -xdt \
  -xqr 1 \
  -xbatch 10000000 \
  -nlp 4 \
  -ms $BEXHOMA_MS \
  -t 1800 \
  -rc 16 \
  -lc 16 \
  -lr 128Gi \
  -rr 128Gi \
  -rss 150Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_clickbench_monetdb.log

report_result $? "ClickBench MonetDB"


#### ClickBench MariaDB ColumnStore (Example-ClickBench.md)
# -dbms MariaDBCS               DBMS under test
# -xdt                          also measure data transfer volume per query
# -xqr 1                        each query runs once (upstream: 3)
# -xbatch 10000000              load in commands of 10M rows, each committed on its own (the same for all DBMS)
# -nlp 4                       4 loading pods in parallel, each loads its quarter of the rows
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -t 1800                       query timeout in seconds
# -rc 16                        CPU requested for the SUT container (upstream: 16 vCPU)
# -lc 16                        CPU limit for the SUT container
# -lr 128Gi                     RAM limit for the SUT container (upstream: 32 GiB; OOMKilled at Q18 with that)
# -rr 128Gi                     RAM requested for the SUT container
# -rss 100Gi                    size of the persistent volume claim
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
bexhoma clickbench \
  -dbms MariaDBCS \
  -xdt \
  -xqr 1 \
  -xbatch 10000000 \
  -nlp 4 \
  -ms $BEXHOMA_MS \
  -t 1800 \
  -rc 16 \
  -lc 16 \
  -lr 128Gi \
  -rr 128Gi \
  -rss 100Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_clickbench_mariadbcs.log

report_result $? "ClickBench MariaDBCS"


#### ClickBench StarRocks (Example-ClickBench.md)
# -dbms StarRocks               DBMS under test
# -xdt                          also measure data transfer volume per query
# -xqr 1                        each query runs once (upstream: 3)
# -xbatch 10000000              load in commands of 10M rows, each committed on its own (the same for all DBMS)
# -nlp 4                       4 loading pods in parallel, each loads its quarter of the rows
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -t 1800                       query timeout in seconds
# -rc 16                        CPU requested for the SUT container (upstream: 16 vCPU)
# -lc 16                        CPU limit for the SUT container
# -lr 32Gi                      RAM limit for the SUT container (upstream: 32 GiB)
# -rr 32Gi                      RAM requested for the SUT container
# -rss 100Gi                    size of the persistent volume claim
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
bexhoma clickbench \
  -dbms StarRocks \
  -xdt \
  -xqr 1 \
  -xbatch 10000000 \
  -nlp 4 \
  -ms $BEXHOMA_MS \
  -t 1800 \
  -rc 16 \
  -lc 16 \
  -lr 32Gi \
  -rr 32Gi \
  -rss 100Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_clickbench_starrocks.log

report_result $? "ClickBench StarRocks"


#### ClickBench StarRocksCluster (Example-ClickBench.md)
# -dbms StarRocksCluster        DBMS under test: one frontend and -nw backends
# -nw 3                         number of backends (workers); each tablet has 3 copies (default of StarRocks)
# -xdt                          also measure data transfer volume per query
# -xqr 1                        each query runs once (upstream: 3)
# -xbatch 10000000              load in commands of 10M rows, each committed on its own (the same for all DBMS)
# -nlp 4                       4 loading pods in parallel, each loads its quarter of the rows
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -t 1800                       query timeout in seconds
# -rc 16                        CPU requested for the SUT container and each backend (upstream: 16 vCPU)
# -lc 16                        CPU limit for the SUT container and each backend
# -lr 32Gi                      RAM limit for the SUT container and each backend (upstream: 32 GiB)
# -rr 32Gi                      RAM requested for the SUT container and each backend
# -rss 100Gi                    size of the persistent volume claim of each backend
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -rnw $BEXHOMA_NODES_WORKER    schedule frontend and backends on these nodes, one pod per node
# -ks no                        remove the SUT at the end
bexhoma clickbench \
  -dbms StarRocksCluster \
  -nw 3 \
  -xdt \
  -xqr 1 \
  -xbatch 10000000 \
  -nlp 4 \
  -ms $BEXHOMA_MS \
  -t 1800 \
  -rc 16 \
  -lc 16 \
  -lr 32Gi \
  -rr 32Gi \
  -rss 100Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_clickbench_starrockscluster.log

report_result $? "ClickBench StarRocksCluster"


#### ClickBench PgDuckDB (Example-ClickBench.md)
# -dbms PgDuckDB                DBMS under test
# -xis                          VACUUM ANALYZE after data load (as upstream)
# -xdt                          also measure data transfer volume per query
# -xqr 1                        each query runs once (upstream: 3)
# -xbatch 10000000              load in commands of 10M rows, each committed on its own (the same for all DBMS)
# -nlp 4                       4 loading pods in parallel, each loads its quarter of the rows
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -t 1800                       query timeout in seconds
# -rc 16                        CPU requested for the SUT container (upstream: 16 vCPU)
# -lc 16                        CPU limit for the SUT container
# -lr 32Gi                      RAM limit for the SUT container (upstream: 32 GiB)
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
  -xis \
  -xdt \
  -xqr 1 \
  -xbatch 10000000 \
  -nlp 4 \
  -ms $BEXHOMA_MS \
  -t 1800 \
  -rc 16 \
  -lc 16 \
  -lr 32Gi \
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
# -xis                          VACUUM ANALYZE after data load (as upstream)
# -xdt                          also measure data transfer volume per query
# -xqr 1                        each query runs once (upstream: 3)
# -xbatch 10000000              load in commands of 10M rows, each committed on its own (the same for all DBMS)
# -nlp 4                       4 loading pods in parallel, each loads its quarter of the rows
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -t 1800                       query timeout in seconds
# -rc 16                        CPU requested for the SUT container (upstream: 16 vCPU)
# -lc 16                        CPU limit for the SUT container
# -lr 32Gi                      RAM limit for the SUT container (upstream: 32 GiB)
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
  -xis \
  -xdt \
  -xqr 1 \
  -xbatch 10000000 \
  -nlp 4 \
  -ms $BEXHOMA_MS \
  -t 1800 \
  -rc 16 \
  -lc 16 \
  -lr 32Gi \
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


###########################################
############## Clean Folder ###############
###########################################


report_total
clean_logs
