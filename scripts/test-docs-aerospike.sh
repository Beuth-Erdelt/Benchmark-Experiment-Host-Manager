#!/bin/bash
# Generates documentation summaries for Aerospike experiments.
#
# Runs a parameterised sequence of bexhoma experiments, waits for each to
# complete, writes logs, and extracts summaries into separate files.
#
# Author: Patrick K. Erdelt
# Copyright (C) 2026 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.

source ./scripts/testfunctions.sh

# Aerospike stops on cl-worker36: its md array lists a member without a sysfs
# entry, and the device scan of the server cannot stat it. Nodes without md arrays:
BEXHOMA_NODE_SUT="cl-worker37"
BEXHOMA_NODES_WORKER="cl-worker37+cl-worker29+cl-worker39"




####################################################
#### Main Example ##################################
####################################################


# Main example: single host Aerospike, data in memory (default), quick, without monitoring
# -dbms Aerospike               DBMS under test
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
# -ar                           wait for the write queues before each benchmarking round
# -lr 16Gi                      RAM limit for the SUT container
# -rr 16Gi                      RAM requested for the SUT container
# -rss 50Gi                     size of the persistent volume claim
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
bexhoma ycsb \
  -dbms Aerospike \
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
  -lr 16Gi \
  -rr 16Gi \
  -rss 50Gi \
  -rnn $BEXHOMA_NODE_SUT \
  -rnl $BEXHOMA_NODE_LOAD \
  -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_aerospike.log

report_result $? "YCSB Aerospike single  sf=1  nbp=1"


####################################################
#### Monitoring ####################################
####################################################


# Monitoring: single host Aerospike with application metrics, at least 1 minute of benchmarking
# -dbms Aerospike               DBMS under test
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
# -ar                           wait for the write queues before each benchmarking round
# -lr 16Gi                      RAM limit for the SUT container
# -rr 16Gi                      RAM requested for the SUT container
# -rss 50Gi                     size of the persistent volume claim
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
bexhoma ycsb \
  -dbms Aerospike \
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
  -lr 16Gi \
  -rr 16Gi \
  -rss 50Gi \
  -rnn $BEXHOMA_NODE_SUT \
  -rnl $BEXHOMA_NODE_LOAD \
  -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_aerospike_monitoring.log

report_result $? "YCSB Aerospike single monitoring  sf=3  nbp=1"


####################################################
#### Persistent Storage ############################
####################################################


# Persistent storage: single host Aerospike, data on the volume (storage engine device), the second run reuses the volume
# -dbms Aerospike               DBMS under test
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
# -ar                           wait for the write queues before each benchmarking round
# -lr 16Gi                      RAM limit for the SUT container
# -rr 16Gi                      RAM requested for the SUT container
# -rsr                          delete and recreate the PVC at experiment start
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class for persistent volumes
# --set deployment[bexhoma-deployment-aerospike].container[dbms].storage_engine=device  data in the file on the volume, only the primary index in RAM
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
bexhoma ycsb \
  -dbms Aerospike \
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
  -lr 16Gi \
  -rr 16Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  --set deployment[bexhoma-deployment-aerospike].container[dbms].storage_engine=device \
  -rnn $BEXHOMA_NODE_SUT \
  -rnl $BEXHOMA_NODE_LOAD \
  -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_aerospike_storage.log

report_result $? "YCSB Aerospike single device PVC  sf=1  nbp=1  nc=2"


####################################################
#### Cluster #######################################
####################################################


# Cluster: 3 Aerospike nodes, replication factor 2, with application metrics
# -dbms Aerospike               DBMS under test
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
# -nbt 64                       threads per benchmarking pod (fewer requests queue on one record: hot keys)
# -nw 3                        number of Aerospike nodes
# -nwr 1                        replicas per record: replication factor 2
# -xop 5                        number of operations for the benchmark phase (in millions), longer than the scrape interval
# -m                            collect SUT resource metrics
# -ma                           collect application-level metrics
# -ar                           wait for the write queues before each benchmarking round
# -lr 16Gi                      RAM limit for the SUT container
# -rr 16Gi                      RAM requested for the SUT container
# -rss 50Gi                     size of the persistent volume claim of each node
# -rnw $BEXHOMA_NODES_WORKER    schedule the Aerospike nodes on these nodes
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
bexhoma ycsb \
  -dbms Aerospike \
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
  -nbt 64 \
  -nw 3 \
  -nwr 1 \
  -xop 5 \
  -m \
  -ma \
  -ar \
  -lr 16Gi \
  -rr 16Gi \
  -rss 50Gi \
  -rnw $BEXHOMA_NODES_WORKER \
  -rnl $BEXHOMA_NODE_LOAD \
  -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_aerospike_cluster.log

report_result $? "YCSB Aerospike cluster 3 replication 2  sf=1  nbp=1"


###########################################
############## Clean Folder ###############
###########################################


report_total
clean_logs
