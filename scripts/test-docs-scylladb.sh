#!/bin/bash
# Generates documentation summaries for ScyllaDB experiments.
#
# Runs a parameterised sequence of bexhoma experiments, waits for each to
# complete, writes logs, and extracts summaries into separate files.
#
# Author: Patrick K. Erdelt
# Copyright (C) 2026 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.

source ./scripts/testfunctions.sh




####################################################
#### Main Example ##################################
####################################################


# Main example: single host ScyllaDB, quick, without monitoring
# -dbms ScyllaDB                DBMS under test
# -sf 1                         scaling factor (number of records in millions)
# -xwl a                        YCSB workload template (a = 50% read / 50% update)
# -xtb 16384                    base ops/s used to compute throughput targets (2^14)
# -xnbf 4                       benchmarking throughput target as a multiple of the base ops/s
# -xnlf 12                      loading throughput target as a multiple of the base ops/s
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -nlt 64                       threads per loader pod
# -nbp 1                        benchmarking pod counts to sweep (comma-separated)
# -nbt 128                      threads per benchmarking pod
# -xop 1                        number of operations for the benchmark phase (in millions)
# -ar                           flush and wait for compactions before each benchmarking round
# -lc 8                         CPU limit for the SUT container (one shard per CPU)
# -lr 16Gi                      RAM limit for the SUT container
# -rr 16Gi                      RAM requested for the SUT container
# -rss 50Gi                     size of the persistent volume claim
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
bexhoma ycsb \
  -dbms ScyllaDB \
  -sf 1 \
  -xwl a \
  -xtb 16384 \
  -xnbf 4 \
  -xnlf 12 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -nlt 64 \
  -nbp 1 \
  -nbt 128 \
  -xop 1 \
  -ar \
  -lc 8 \
  -lr 16Gi \
  -rr 16Gi \
  -rss 50Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_scylladb.log

report_result $? "YCSB ScyllaDB single  sf=1  nbp=1"


####################################################
#### Monitoring ####################################
####################################################


# Monitoring: single host ScyllaDB with application metrics, at least 1 minute of benchmarking
# -dbms ScyllaDB                DBMS under test
# -sf 3                         scaling factor (number of records in millions)
# -xwl a                        YCSB workload template (a = 50% read / 50% update)
# -xtb 16384                    base ops/s used to compute throughput targets (2^14)
# -xnbf 4                       benchmarking throughput target as a multiple of the base ops/s
# -xnlf 12                      loading throughput target as a multiple of the base ops/s
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -nlt 64                       threads per loader pod
# -nbp 1                        benchmarking pod counts to sweep (comma-separated)
# -nbt 128                      threads per benchmarking pod
# -xop 10                       number of operations for the benchmark phase (in millions), longer than the scrape interval
# -m                            collect SUT resource metrics
# -ma                           collect application-level metrics
# -ar                           flush and wait for compactions before each benchmarking round
# -lc 8                         CPU limit for the SUT container (one shard per CPU)
# -lr 16Gi                      RAM limit for the SUT container
# -rr 16Gi                      RAM requested for the SUT container
# -rss 50Gi                     size of the persistent volume claim
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
bexhoma ycsb \
  -dbms ScyllaDB \
  -sf 3 \
  -xwl a \
  -xtb 16384 \
  -xnbf 4 \
  -xnlf 12 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -nlt 64 \
  -nbp 1 \
  -nbt 128 \
  -xop 10 \
  -m \
  -ma \
  -ar \
  -lc 8 \
  -lr 16Gi \
  -rr 16Gi \
  -rss 50Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_scylladb_monitoring.log

report_result $? "YCSB ScyllaDB single monitoring  sf=3  nbp=1"


####################################################
#### Persistent Storage ############################
####################################################


# Persistent storage: single host ScyllaDB
# -dbms ScyllaDB                DBMS under test
# -sf 1                         scaling factor (number of records in millions)
# -xwl a                        YCSB workload template (a = 50% read / 50% update)
# -xtb 16384                    base ops/s used to compute throughput targets (2^14)
# -xnbf 4                       benchmarking throughput target as a multiple of the base ops/s
# -xnlf 12                      loading throughput target as a multiple of the base ops/s
# -nc 2                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -nlt 64                       threads per loader pod
# -nbp 1                        benchmarking pod counts to sweep (comma-separated)
# -nbt 128                      threads per benchmarking pod
# -xop 5                        number of operations for the benchmark phase (in millions), longer than the scrape interval
# -m                            collect SUT resource metrics
# -ma                           collect application-level metrics
# -ar                           flush and wait for compactions before each benchmarking round
# -lc 8                         CPU limit for the SUT container (one shard per CPU)
# -lr 16Gi                      RAM limit for the SUT container
# -rr 16Gi                      RAM requested for the SUT container
# -rsr                          delete and recreate the PVC at experiment start
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class for persistent volumes
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
bexhoma ycsb \
  -dbms ScyllaDB \
  -sf 1 \
  -xwl a \
  -xtb 16384 \
  -xnbf 4 \
  -xnlf 12 \
  -nc 2 \
  -ne 1 \
  -nlp 8 \
  -nlt 64 \
  -nbp 1 \
  -nbt 128 \
  -xop 5 \
  -m \
  -ma \
  -ar \
  -lc 8 \
  -lr 16Gi \
  -rr 16Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_scylladb_storage.log

report_result $? "YCSB ScyllaDB single PVC  sf=1  nbp=1  nc=2"


####################################################
#### Variants ######################################
####################################################


# Variant cluster: 3 ScyllaDB nodes
# -dbms ScyllaDB                DBMS under test
# -sf 1                         scaling factor (number of records in millions)
# -xwl a                        YCSB workload template (a = 50% read / 50% update)
# -xtb 16384                    base ops/s used to compute throughput targets (2^14)
# -xnbf 4                       benchmarking throughput target as a multiple of the base ops/s
# -xnlf 12                      loading throughput target as a multiple of the base ops/s
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -nlt 64                       threads per loader pod
# -nbp 1                        benchmarking pod counts to sweep (comma-separated)
# -nbt 128                      threads per benchmarking pod
# -nw 3                         number of worker nodes
# -xop 5                        number of operations for the benchmark phase (in millions), longer than the scrape interval
# -m                            collect SUT resource metrics
# -ma                           collect application-level metrics
# -ar                           flush and wait for compactions before each benchmarking round
# -lc 8                         CPU limit for the SUT container (one shard per CPU)
# -lr 16Gi                      RAM limit for the SUT container
# -rr 16Gi                      RAM requested for the SUT container
# -rss 50Gi                     size of the persistent volume claim
# -rnw $BEXHOMA_NODES_WORKER    schedule worker pods on these nodes (joined by '+')
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
bexhoma ycsb \
  -dbms ScyllaDB \
  -sf 1 \
  -xwl a \
  -xtb 16384 \
  -xnbf 4 \
  -xnlf 12 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -nlt 64 \
  -nbp 1 \
  -nbt 128 \
  -nw 3 \
  -xop 5 \
  -m \
  -ma \
  -ar \
  -lc 8 \
  -lr 16Gi \
  -rr 16Gi \
  -rss 50Gi \
  -rnw $BEXHOMA_NODES_WORKER \
  -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_scylladb_cluster.log

report_result $? "YCSB ScyllaDB cluster 3  sf=1  nbp=1"


# Variant replication: 3 ScyllaDB nodes and replication factor 3
# -dbms ScyllaDB                DBMS under test
# -sf 1                         scaling factor (number of records in millions)
# -xwl a                        YCSB workload template (a = 50% read / 50% update)
# -xtb 16384                    base ops/s used to compute throughput targets (2^14)
# -xnbf 4                       benchmarking throughput target as a multiple of the base ops/s
# -xnlf 12                      loading throughput target as a multiple of the base ops/s
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -nlt 64                       threads per loader pod
# -nbp 1                        benchmarking pod counts to sweep (comma-separated)
# -nbt 128                      threads per benchmarking pod
# -nw 3                         number of worker nodes
# -nwr 3                        replication factor of the keyspace
# -xop 5                        number of operations for the benchmark phase (in millions), longer than the scrape interval
# -m                            collect SUT resource metrics
# -ma                           collect application-level metrics
# -ar                           flush and wait for compactions before each benchmarking round
# -lc 8                         CPU limit for the SUT container (one shard per CPU)
# -lr 16Gi                      RAM limit for the SUT container
# -rr 16Gi                      RAM requested for the SUT container
# -rss 50Gi                     size of the persistent volume claim
# -rnw $BEXHOMA_NODES_WORKER    schedule worker pods on these nodes (joined by '+')
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
bexhoma ycsb \
  -dbms ScyllaDB \
  -sf 1 \
  -xwl a \
  -xtb 16384 \
  -xnbf 4 \
  -xnlf 12 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -nlt 64 \
  -nbp 1 \
  -nbt 128 \
  -nw 3 \
  -nwr 3 \
  -xop 5 \
  -m \
  -ma \
  -ar \
  -lc 8 \
  -lr 16Gi \
  -rr 16Gi \
  -rss 50Gi \
  -rnw $BEXHOMA_NODES_WORKER \
  -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_scylladb_replica.log

report_result $? "YCSB ScyllaDB cluster 3 replication 3  sf=1  nbp=1"


# Variant tablets: 3 ScyllaDB nodes, replication factor 3, keyspace with tablets and with vnodes
# -dbms ScyllaDB                DBMS under test
# -sf 1                         scaling factor (number of records in millions)
# -xwl a                        YCSB workload template (a = 50% read / 50% update)
# -xtb 16384                    base ops/s used to compute throughput targets (2^14)
# -xnbf 4                       benchmarking throughput target as a multiple of the base ops/s
# -xnlf 12                      loading throughput target as a multiple of the base ops/s
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -nlt 64                       threads per loader pod
# -nbp 1                        benchmarking pod counts to sweep (comma-separated)
# -nbt 128                      threads per benchmarking pod
# -nw 3                         number of worker nodes
# -nwr 3                        replication factor of the keyspace
# -xddl tablets=true,false      keyspace with tablets and with vnodes, one configuration each
# -xop 5                        number of operations for the benchmark phase (in millions), longer than the scrape interval
# -m                            collect SUT resource metrics
# -ma                           collect application-level metrics
# -ar                           flush and wait for compactions before each benchmarking round
# -lc 8                         CPU limit for the SUT container (one shard per CPU)
# -lr 16Gi                      RAM limit for the SUT container
# -rr 16Gi                      RAM requested for the SUT container
# -rss 50Gi                     size of the persistent volume claim
# -rnw $BEXHOMA_NODES_WORKER    schedule worker pods on these nodes (joined by '+')
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
bexhoma ycsb \
  -dbms ScyllaDB \
  -sf 1 \
  -xwl a \
  -xtb 16384 \
  -xnbf 4 \
  -xnlf 12 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -nlt 64 \
  -nbp 1 \
  -nbt 128 \
  -nw 3 \
  -nwr 3 \
  -xddl tablets=true,false \
  -xop 5 \
  -m \
  -ma \
  -ar \
  -lc 8 \
  -lr 16Gi \
  -rr 16Gi \
  -rss 50Gi \
  -rnw $BEXHOMA_NODES_WORKER \
  -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_scylladb_tablets.log

report_result $? "YCSB ScyllaDB cluster 3 replication 3 tablets/vnodes  sf=1  nbp=1"


# Comparison: Cassandra and ScyllaDB, 3 nodes and replication factor 3 each, one after the other
# -dbms Cassandra ScyllaDB      DBMS under test
# -sf 1                         scaling factor (number of records in millions)
# -xwl a                        YCSB workload template (a = 50% read / 50% update)
# -xtb 16384                    base ops/s used to compute throughput targets (2^14)
# -xnbf 4                       benchmarking throughput target as a multiple of the base ops/s
# -xnlf 12                      loading throughput target as a multiple of the base ops/s
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -nlt 64                       threads per loader pod
# -nbp 1                        benchmarking pod counts to sweep (comma-separated)
# -nbt 128                      threads per benchmarking pod
# -nw 3                         number of worker nodes
# -nwr 3                        replication factor of the keyspace
# -xop 5                        number of operations for the benchmark phase (in millions), longer than the scrape interval
# -m                            collect SUT resource metrics
# -ma                           collect application-level metrics
# -ar                           flush and wait for compactions before each benchmarking round
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -mse 1                        one DBMS at a time on the worker nodes
# -lc 8                         CPU limit for the SUT container (one shard per CPU)
# -lr 16Gi                      RAM limit for the SUT container
# -rc 8                         CPU requested for the SUT container
# -rr 16Gi                      RAM requested for the SUT container
# -rss 50Gi                     size of the persistent volume claim
# -rnw $BEXHOMA_NODES_WORKER    schedule worker pods on these nodes (joined by '+')
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
bexhoma ycsb \
  -dbms Cassandra ScyllaDB \
  -sf 1 \
  -xwl a \
  -xtb 16384 \
  -xnbf 4 \
  -xnlf 12 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -nlt 64 \
  -nbp 1 \
  -nbt 128 \
  -nw 3 \
  -nwr 3 \
  -xop 5 \
  -m \
  -ma \
  -ar \
  -ms $BEXHOMA_MS \
  -mse 1 \
  -lc 8 \
  -lr 16Gi \
  -rc 8 \
  -rr 16Gi \
  -rss 50Gi \
  -rnw $BEXHOMA_NODES_WORKER \
  -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_scylladb_cassandra.log

report_result $? "YCSB Cassandra and ScyllaDB cluster 3 replication 3  sf=1  nbp=1"


###########################################
############## Clean Folder ###############
###########################################


report_total
clean_logs
