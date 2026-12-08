#!/bin/bash
# Generates test logs for CedarDB, one run per workload that works on it.
#
# Runs a parameterised sequence of bexhoma experiments, waits for each to
# complete, writes logs to logs_tests/local (not in the repository), and
# extracts summaries into separate files.
#
# Author: Patrick K. Erdelt
# Copyright (C) 2020 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.


source ./scripts/testfunctions.sh

LOG_DIR="./logs_tests/local"
prepare_logs


#### TPC-H Monitoring (Example-TPC-H.md)
# -dbms CedarDB                 DBMS under test
# -sf 3                         scaling factor (controls database size in GB)
# -nc 2                         two runs, the second restarts the SUT on the same data
# -nlp 8                        number of data loader pods
# -nlt 8                        threads per loader pod
# -xii                          create indexes after data load
# -xic                          enforce constraints after data load
# -xis                          run ANALYZE after data load
# -xdt                          also measure data transfer volume per query
# -m                            collect SUT resource metrics
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lr 64Gi                      RAM limit for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rsr                          delete any existing PVC for the SUT before starting
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class of the persistent volume
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ar                           run the reset scripts before each round
# -ks no                        remove the SUT at the end
bexhoma tpch \
  -dbms CedarDB \
  -sf 3 \
  -nc 2 \
  -nlp 8 \
  -nlt 8 \
  -xii -xic -xis \
  -xdt \
  -m \
  -ms $BEXHOMA_MS \
  -lr 64Gi \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ar \
  -ks no \
  run &>$LOG_DIR/doc_tpch_testcase_cedardb_monitoring.log

report_result $? "TPC-H CedarDB monitoring  sf=3"


#### SSB normal schema
# -dbms CedarDB                 DBMS under test
# -sf 1                         scaling factor (lineorder has about 6 million rows per SF)
# -nc 2                         two runs, the second restarts the SUT on the same data
# -nlp 8                        number of loader pods
# -xii                          create indexes after data load
# -xic                          add primary and foreign keys after data load
# -xis                          run statistics after data load
# -xdt                          also measure data transfer volume per query
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lr 64Gi                      RAM limit for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rsr                          delete any existing PVC for the SUT before starting
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class of the persistent volume
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ar                           run the reset scripts before each round
# -ks no                        remove the SUT at the end
bexhoma ssb \
  -dbms CedarDB \
  -sf 1 \
  -nc 2 \
  -nlp 8 \
  -xii -xic -xis \
  -xdt \
  -ms $BEXHOMA_MS \
  -lr 64Gi \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ar \
  -ks no \
  run &>$LOG_DIR/doc_ssb_testcase_cedardb_normal.log

report_result $? "SSB CedarDB normal  sf=1"


#### SSB flat schema
# -dbms CedarDB                 DBMS under test
# -sf 1                         scaling factor (lineorder has about 6 million rows per SF)
# -xsv flat                     one denormalized table lineorder_flat
# -nc 2                         two runs, the second restarts the SUT on the same data
# -nlp 8                        number of loader pods
# -xii                          create indexes after data load
# -xis                          run statistics after data load
# -xdt                          also measure data transfer volume per query
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lr 64Gi                      RAM limit for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rsr                          delete any existing PVC for the SUT before starting
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class of the persistent volume
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ar                           run the reset scripts before each round
# -ks no                        remove the SUT at the end
bexhoma ssb \
  -dbms CedarDB \
  -sf 1 \
  -xsv flat \
  -nc 2 \
  -nlp 8 \
  -xii -xis \
  -xdt \
  -ms $BEXHOMA_MS \
  -lr 64Gi \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ar \
  -ks no \
  run &>$LOG_DIR/doc_ssb_testcase_cedardb_flat.log

report_result $? "SSB CedarDB flat  sf=1"


#### ClickBench
# -dbms CedarDB                 DBMS under test
# -xis                          run statistics after data load
# -xbatch 10000000              load in commands of 10M rows, each committed on its own (the same for all DBMS)
# -xdt                          also measure data transfer volume per query
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -t 1800                       query timeout in seconds
# -lc 16                        CPU limit for the SUT container
# -lr 32Gi                      RAM limit for the SUT container (upstream: 32 GiB)
# -rc 16                        CPU requested for the SUT container (upstream: 16 vCPU)
# -rr 32Gi                      RAM requested for the SUT container
# -rss 150Gi                    size of the persistent volume claim
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
bexhoma clickbench \
  -dbms CedarDB \
  -xis \
  -xbatch 10000000 \
  -xdt \
  -ms $BEXHOMA_MS \
  -t 1800 \
  -lc 16 \
  -lr 32Gi \
  -rc 16 \
  -rr 32Gi \
  -rss 150Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/doc_clickbench_testcase_cedardb.log

report_result $? "ClickBench CedarDB"


#### YCSB workload c
# Read-only: the run to judge YCSB by, no write conflicts.
# -dbms CedarDB                 DBMS under test
# -sf 1                         scaling factor (number of records in millions)
# -xwl c                        YCSB workload template (100% read)
# -xtb 16384                    base ops/s used to compute throughput targets (2^14)
# -xnbf 2                       throughput target as a multiple of the base ops/s
# -xnlf 1                       loading throughput target as a multiple of the base ops/s
# -nc 2                         two runs, the second restarts the SUT on the same data
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -nlt 64                       threads per loader pod
# -nbp 1                        benchmarking pod counts to sweep (comma-separated)
# -nbt 64                       threads per benchmarking pod
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lr 64Gi                      RAM limit for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rsr                          delete any existing PVC for the SUT before starting
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class of the persistent volume
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ar                           run the reset scripts before each round
# -ks no                        remove the SUT at the end
bexhoma ycsb \
  -dbms CedarDB \
  -sf 1 \
  -xwl c \
  -xtb 16384 \
  -xnbf 2 \
  -xnlf 1 \
  -nc 2 \
  -ne 1 \
  -nlp 8 \
  -nlt 64 \
  -nbp 1 \
  -nbt 64 \
  -ms $BEXHOMA_MS \
  -lr 64Gi \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ar \
  -ks no \
  run &>$LOG_DIR/doc_ycsb_testcase_cedardb_read.log

report_result $? "YCSB CedarDB workload c  sf=1"


#### YCSB workload a
# Known: about 0.4% of the updates fail with "conflict with concurrent transaction",
# YCSB does not retry them, so the test "contains FAILED column" fails.
# -dbms CedarDB                 DBMS under test
# -sf 1                         scaling factor (number of records in millions)
# -xwl a                        YCSB workload template (50% read / 50% update)
# -xtb 16384                    base ops/s used to compute throughput targets (2^14)
# -xnbf 2                       throughput target as a multiple of the base ops/s
# -xnlf 1                       loading throughput target as a multiple of the base ops/s
# -nc 2                         two runs, the second restarts the SUT on the same data
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -nlt 64                       threads per loader pod
# -nbp 1                        benchmarking pod counts to sweep (comma-separated)
# -nbt 64                       threads per benchmarking pod
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lr 64Gi                      RAM limit for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rsr                          delete any existing PVC for the SUT before starting
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class of the persistent volume
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ar                           run the reset scripts before each round
# -ks no                        remove the SUT at the end
bexhoma ycsb \
  -dbms CedarDB \
  -sf 1 \
  -xwl a \
  -xtb 16384 \
  -xnbf 2 \
  -xnlf 1 \
  -nc 2 \
  -ne 1 \
  -nlp 8 \
  -nlt 64 \
  -nbp 1 \
  -nbt 64 \
  -ms $BEXHOMA_MS \
  -lr 64Gi \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ar \
  -ks no \
  run &>$LOG_DIR/doc_ycsb_testcase_cedardb_update.log

report_result $? "YCSB CedarDB workload a  sf=1"


#### YCSB Scale Loading (Example-YCSB.md)
# No -rst: every configuration loads, a volume would be reused.
# -dbms CedarDB                 DBMS under test
# -sf 1                         scaling factor (number of records in millions)
# -xwl c                        YCSB workload template (100% read)
# -xtb 16384                    base ops/s used to compute throughput targets (2^14)
# -xnbf 2                       throughput target as a multiple of the base ops/s
# -xnlf 1,4                     loading throughput target as a multiple of the base ops/s
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 1,8                      number of data loader pods
# -nlt 64                       threads per loader pod
# -nbp 1                        benchmarking pod counts to sweep (comma-separated)
# -nbt 64                       threads per benchmarking pod
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lr 64Gi                      RAM limit for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
bexhoma ycsb \
  -dbms CedarDB \
  -sf 1 \
  -xwl c \
  -xtb 16384 \
  -xnbf 2 \
  -xnlf 1,4 \
  -nc 1 \
  -ne 1 \
  -nlp 1,8 \
  -nlt 64 \
  -nbp 1 \
  -nbt 64 \
  -ms $BEXHOMA_MS \
  -lr 64Gi \
  -rr 64Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/doc_ycsb_testcase_cedardb_loading.log

report_result $? "YCSB CedarDB loading  sf=1  nlp=1,8"


#### Benchbase tpcc
# Target above what the DBMS reaches, so the throughput is not capped.
# READ_COMMITTED runs as repeatable read on CedarDB.
# -dbms CedarDB                 DBMS under test
# -sf 16                        scaling factor (controls database size)
# -xbt tpcc                     Benchbase benchmark type
# -xsd 5                        benchmark duration in minutes
# -xtb 16384                    base ops/s used to compute the throughput target
# -xnbf 1                       throughput target as a multiple of the base ops/s
# -nc 2                         two runs, the second restarts the SUT on the same data
# -nbp 1                        benchmarking pod counts to sweep (comma-separated)
# -nbt 16                       threads per benchmarking pod
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lr 64Gi                      RAM limit for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rsr                          delete any existing PVC for the SUT before starting
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class of the persistent volume
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ar                           run the reset scripts before each round
# -ks no                        remove the SUT at the end
bexhoma benchbase \
  -dbms CedarDB \
  -sf 16 \
  -xbt tpcc \
  -xsd 5 \
  -xtb 16384 \
  -xnbf 1 \
  -nc 2 \
  -nbp 1 \
  -nbt 16 \
  -ms $BEXHOMA_MS \
  -lr 64Gi \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ar \
  -ks no \
  run &>$LOG_DIR/doc_benchbase_testcase_tpcc_cedardb_simple.log

report_result $? "Benchbase CedarDB tpcc  sf=16"


#### Benchbase ycsb
# -dbms CedarDB                 DBMS under test
# -sf 1                         scaling factor (controls database size)
# -xbt ycsb                     Benchbase benchmark type
# -xwl a                        YCSB workload letter
# -xsd 5                        benchmark duration in minutes
# -xtb 1024                     base ops/s used to compute the throughput target
# -xnbf 16                      throughput target as a multiple of the base ops/s
# -nc 2                         two runs, the second restarts the SUT on the same data
# -nbp 1                        benchmarking pod counts to sweep (comma-separated)
# -nbt 100                      threads per benchmarking pod
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lr 64Gi                      RAM limit for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rsr                          delete any existing PVC for the SUT before starting
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class of the persistent volume
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ar                           run the reset scripts before each round
# -ks no                        remove the SUT at the end
bexhoma benchbase \
  -dbms CedarDB \
  -sf 1 \
  -xbt ycsb \
  -xwl a \
  -xsd 5 \
  -xtb 1024 \
  -xnbf 16 \
  -nc 2 \
  -nbp 1 \
  -nbt 100 \
  -ms $BEXHOMA_MS \
  -lr 64Gi \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ar \
  -ks no \
  run &>$LOG_DIR/doc_benchbase_testcase_ycsb_cedardb_simple.log

report_result $? "Benchbase CedarDB ycsb  sf=1"


#### Benchbase chbenchmark
# Known: runs, but num_errors is not 0 and no test reports it: Q22 always fails (GROUP BY and
# ORDER BY spell substring() differently), Q15 fails when terminals overlap (same view).
# -dbms CedarDB                 DBMS under test
# -sf 10                        scaling factor (controls database size)
# -xbt chbenchmark              Benchbase benchmark type
# -xsd 5                        benchmark duration in minutes
# -xtb 1024                     base ops/s used to compute the throughput target
# -xnbf 16                      throughput target as a multiple of the base ops/s
# -nc 2                         two runs, the second restarts the SUT on the same data
# -nbp 1                        benchmarking pod counts to sweep (comma-separated)
# -nbt 100                      threads per benchmarking pod
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lr 64Gi                      RAM limit for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rsr                          delete any existing PVC for the SUT before starting
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class of the persistent volume
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ar                           run the reset scripts before each round
# -ks no                        remove the SUT at the end
bexhoma benchbase \
  -dbms CedarDB \
  -sf 10 \
  -xbt chbenchmark \
  -xsd 5 \
  -xtb 1024 \
  -xnbf 16 \
  -nc 2 \
  -nbp 1 \
  -nbt 100 \
  -ms $BEXHOMA_MS \
  -lr 64Gi \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ar \
  -ks no \
  run &>$LOG_DIR/doc_benchbase_testcase_chbenchmark_cedardb_simple.log

report_result $? "Benchbase CedarDB chbenchmark  sf=10"


####################################################
#### Refresh Stream ################################
####################################################


#### TPC-H Refresh Stream (Example-TPC-H.md)
# TPC-H with a refresh stream on CedarDB: the loader image of PostgreSQL applies RF1 and RF2, since CedarDB speaks the PostgreSQL protocol
# -dbms CedarDB                 DBMS under test
# -sf 1                         scaling factor (controls database size in GB)
# -ne 3                         parallel query streams
# -xrs 3                        refresh stream: apply 3 RF1+RF2 pairs per benchmarking round, in parallel with the query streams
# -nlp 8                        number of data loader pods
# -nlt 8                        threads per loader pod
# -xii                          create indexes after data load
# -xic                          enforce constraints after data load
# -xis                          run ANALYZE after data load
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lr 64Gi                      RAM limit for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rss 50Gi                     size of the persistent volume claim
# -rnn $BEXHOMA_NODE_SUT
# -rnl $BEXHOMA_NODE_LOAD
# -rnb $BEXHOMA_NODE_BENCHMARK
# -ks no                        remove the SUT at the end
bexhoma tpch \
  -dbms CedarDB \
  -sf 1 \
  -ne 3 \
  -xrs 3 \
  -nlp 8 \
  -nlt 8 \
  -xii -xic -xis \
  -ms $BEXHOMA_MS \
  -lr 64Gi \
  -rr 64Gi \
  -rss 50Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_cedardb_refresh.log

report_result $? "TPC-H CedarDB refresh  sf=1  ne=3"


###########################################
############## Clean Folder ###############
###########################################


report_total
clean_logs
