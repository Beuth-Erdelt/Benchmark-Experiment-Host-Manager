#!/bin/bash
# Generates documentation summaries for StarRocks experiments.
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
#### Main Example #################################
####################################################


# Main example: TPC-H on StarRocks, quick, without monitoring
# -dbms StarRocks               DBMS under test
# -sf 1                         scaling factor (controls database size in GB)
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -xdt                          also measure data transfer volume per query
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lc 16                        CPU limit for the SUT container
# -lr 64Gi                      RAM limit for the SUT container
# -rc 16                        CPU requested for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
bexhoma tpch \
  -dbms StarRocks \
  -sf 1 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -xdt \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrocks.log

report_result $? "TPC-H StarRocks  sf=1"



####################################################
#### Monitoring ###################################
####################################################


# Monitoring: TPC-H on StarRocks at SF 10 with application metrics, at least 1 minute of benchmarking
# -dbms StarRocks               DBMS under test
# -sf 10                        scaling factor (controls database size in GB)
# -xqr 10                       repeat each query 10 times, so the benchmarking phase lasts long enough for monitoring
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -xdt                          also measure data transfer volume per query
# -m                            collect SUT resource metrics
# -ma                           collect application-level metrics
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lc 16                        CPU limit for the SUT container
# -lr 64Gi                      RAM limit for the SUT container
# -rc 16                        CPU requested for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
bexhoma tpch \
  -dbms StarRocks \
  -sf 10 \
  -xqr 10 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrocks_monitoring.log

report_result $? "TPC-H StarRocks monitoring  sf=10"



####################################################
#### Persistent Storage ###########################
####################################################


# Persistent storage: TPC-H on StarRocks, the second run finds the data on the volume
# -dbms StarRocks               DBMS under test
# -sf 10                        scaling factor (controls database size in GB)
# -nc 2                         number of repeated runs per configuration (2nd run: data survives the SUT restart)
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -xdt                          also measure data transfer volume per query
# -m                            collect SUT resource metrics
# -ma                           collect application-level metrics
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lc 16                        CPU limit for the SUT container
# -lr 64Gi                      RAM limit for the SUT container
# -rc 16                        CPU requested for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rsr                          delete any existing PVC for the SUT before starting
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class for persistent volumes
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
bexhoma tpch \
  -dbms StarRocks \
  -sf 10 \
  -nc 2 \
  -ne 1 \
  -nlp 8 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrocks_storage.log

report_result $? "TPC-H StarRocks  sf=10  nc=2"



####################################################
#### Variants #####################################
####################################################


# Variant key model: TPC-H on Duplicate Key and on Primary Key tables, with a refresh stream (RF2 deletes)
# -dbms StarRocks               DBMS under test
# -sf 1                         scaling factor (controls database size in GB)
# -xddl table_type=duplicate,primary DDL parameter sweep: Duplicate Key and Primary Key tables
# -ne 3                         parallel query streams
# -xrs 3                        refresh stream: apply 3 RF1+RF2 pairs per benchmarking round, in parallel with the query streams
# -nlp 8                        number of data loader pods
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lc 16                        CPU limit for the SUT container
# -lr 64Gi                      RAM limit for the SUT container
# -rc 16                        CPU requested for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rss 50Gi                     size of the persistent volume claim
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
bexhoma tpch \
  -dbms StarRocks \
  -sf 1 \
  -xddl table_type=duplicate,primary \
  -ne 3 \
  -xrs 3 \
  -nlp 8 \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rss 50Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrocks_ddl.log

report_result $? "TPC-H StarRocks table_type  sf=1  ne=3  xrs=3"



####################################################
#### TPC-DS #######################################
####################################################


# TPC-DS on StarRocks
# -dbms StarRocks               DBMS under test
# -sf 3                         scaling factor (controls database size in GB)
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -xdt                          also measure data transfer volume per query
# -m                            collect SUT resource metrics
# -ma                           collect application-level metrics
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lc 16                        CPU limit for the SUT container
# -lr 64Gi                      RAM limit for the SUT container
# -rc 16                        CPU requested for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rsr                          delete any existing PVC for the SUT before starting
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class for persistent volumes
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
bexhoma tpcds \
  -dbms StarRocks \
  -sf 3 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpcds_starrocks.log

report_result $? "TPC-DS StarRocks  sf=3"



####################################################
#### SSB ##########################################
####################################################


# SSB on StarRocks, star schema
# -dbms StarRocks               DBMS under test
# -sf 10                        scaling factor (controls database size in GB)
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -xdt                          also measure data transfer volume per query
# -m                            collect SUT resource metrics
# -ma                           collect application-level metrics
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lc 16                        CPU limit for the SUT container
# -lr 64Gi                      RAM limit for the SUT container
# -rc 16                        CPU requested for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
bexhoma ssb \
  -dbms StarRocks \
  -sf 10 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_ssb_starrocks.log

report_result $? "SSB StarRocks  sf=10"


# SSB on StarRocks, flat schema
# -dbms StarRocks               DBMS under test
# -sf 10                        scaling factor (controls database size in GB)
# -xsv flat                     denormalized schema lineorder_flat
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -xdt                          also measure data transfer volume per query
# -m                            collect SUT resource metrics
# -ma                           collect application-level metrics
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lc 16                        CPU limit for the SUT container
# -lr 64Gi                      RAM limit for the SUT container
# -rc 16                        CPU requested for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
bexhoma ssb \
  -dbms StarRocks \
  -sf 10 \
  -xsv flat \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_ssb_starrocks_flat.log

report_result $? "SSB StarRocks flat  sf=10"



####################################################
#### Refresh Stream ###############################
####################################################


# TPC-H with a refresh stream on StarRocks: 3 query streams and one RF1/RF2 stream in parallel
# -dbms StarRocks               DBMS under test
# -sf 1                         scaling factor (controls database size in GB)
# -ne 3                         parallel query streams
# -xrs 3                        refresh stream: apply 3 RF1+RF2 pairs per benchmarking round, in parallel with the query streams
# -nlp 8                        number of data loader pods
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lc 16                        CPU limit for the SUT container
# -lr 64Gi                      RAM limit for the SUT container
# -rc 16                        CPU requested for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rss 50Gi                     size of the persistent volume claim
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -ks no                        remove the SUT at the end
bexhoma tpch \
  -dbms StarRocks \
  -sf 1 \
  -ne 3 \
  -xrs 3 \
  -nlp 8 \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rss 50Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrocks_refresh.log

report_result $? "TPC-H StarRocks refresh  sf=1  ne=3"



####################################################
#### Cluster ######################################
####################################################


# TPC-H on StarRocksCluster: 3 backends, the second run finds the data on the volumes
# -dbms StarRocksCluster        DBMS under test: one frontend and -nw backends
# -sf 10                        scaling factor (controls database size in GB)
# -nc 2                         number of repeated runs per configuration (2nd run: data survives the SUT restart)
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -nw 3                         number of backends (workers)
# -xdt                          also measure data transfer volume per query
# -m                            collect SUT resource metrics
# -ma                           collect application-level metrics
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lc 16                        CPU limit for the SUT container
# -lr 64Gi                      RAM limit for the SUT container
# -rc 16                        CPU requested for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rsr                          delete any existing PVC for the SUT before starting
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class for persistent volumes
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -rnw $BEXHOMA_NODES_WORKER    schedule frontend and backends on these nodes, one pod per node
# -ks no                        remove the SUT at the end
bexhoma tpch \
  -dbms StarRocksCluster \
  -sf 10 \
  -nc 2 \
  -ne 1 \
  -nlp 8 \
  -nw 3 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrockscluster.log

report_result $? "TPC-H StarRocksCluster  sf=10  nw=3  nc=2"


# TPC-H on StarRocksCluster: 1 and 3 copies of each tablet on 3 backends
# -dbms StarRocksCluster        DBMS under test: one frontend and -nw backends
# -sf 10                        scaling factor (controls database size in GB)
# -xddl replication_num=1,3     DDL parameter sweep: 1 and 3 copies of each tablet
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -nw 3                         number of backends (workers)
# -xdt                          also measure data transfer volume per query
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lc 16                        CPU limit for the SUT container
# -lr 64Gi                      RAM limit for the SUT container
# -rc 16                        CPU requested for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -rnw $BEXHOMA_NODES_WORKER    schedule frontend and backends on these nodes, one pod per node
# -ks no                        remove the SUT at the end
bexhoma tpch \
  -dbms StarRocksCluster \
  -sf 10 \
  -xddl replication_num=1,3 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -nw 3 \
  -xdt \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrockscluster_copies.log

report_result $? "TPC-H StarRocksCluster replication_num  sf=10  nw=3"


# TPC-DS on StarRocksCluster: 3 backends
# -dbms StarRocksCluster        DBMS under test: one frontend and -nw backends
# -sf 3                         scaling factor (controls database size in GB)
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -nw 3                         number of backends (workers)
# -xdt                          also measure data transfer volume per query
# -m                            collect SUT resource metrics
# -ma                           collect application-level metrics
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lc 16                        CPU limit for the SUT container
# -lr 64Gi                      RAM limit for the SUT container
# -rc 16                        CPU requested for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rsr                          delete any existing PVC for the SUT before starting
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class for persistent volumes
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -rnw $BEXHOMA_NODES_WORKER    schedule frontend and backends on these nodes, one pod per node
# -ks no                        remove the SUT at the end
bexhoma tpcds \
  -dbms StarRocksCluster \
  -sf 3 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -nw 3 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_tpcds_starrockscluster.log

report_result $? "TPC-DS StarRocksCluster  sf=3  nw=3"


# SSB on StarRocksCluster: 3 backends, star schema
# -dbms StarRocksCluster        DBMS under test: one frontend and -nw backends
# -sf 10                        scaling factor (controls database size in GB)
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -nw 3                         number of backends (workers)
# -xdt                          also measure data transfer volume per query
# -m                            collect SUT resource metrics
# -ma                           collect application-level metrics
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lc 16                        CPU limit for the SUT container
# -lr 64Gi                      RAM limit for the SUT container
# -rc 16                        CPU requested for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -rnw $BEXHOMA_NODES_WORKER    schedule frontend and backends on these nodes, one pod per node
# -ks no                        remove the SUT at the end
bexhoma ssb \
  -dbms StarRocksCluster \
  -sf 10 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -nw 3 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_ssb_starrockscluster.log

report_result $? "SSB StarRocksCluster  sf=10  nw=3"


#### TPC-H Shared-Nothing and Shared-Data (Example-StarRocks.md)
# -dbms StarRocks StarRocksS3   shared-nothing and shared-data
# -sf 3                         scaling factor (controls database size in GB)
# -xqr 2                        run each query twice in a row (shared-data: 2nd run reads from the cache)
# -nc 2                         repetitions: 2nd run restarts the SUT on the same volume and bucket, with an empty cache
# -ne 1                         parallel client counts to sweep
# -nlp 8                        number of data loader pods
# -xdt                          also measure data transfer volume per query
# -m                            hardware metrics of the SUT
# -ma                           application metrics (S3 counters of StarRocks)
# -ms 1                         one DBMS at a time, so that they do not compete for the node
# -lc 16                        CPU limit for the SUT container
# -lr 64Gi                      RAM limit for the SUT container
# -rc 16                        CPU requested for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rsr                          delete any existing PVC (and bucket) for the SUT before starting
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class for persistent volumes
# -rnn $BEXHOMA_NODE_SUT
# -rnl $BEXHOMA_NODE_LOAD
# -rnb $BEXHOMA_NODE_BENCHMARK
# -ks no                        remove the SUT at the end
bexhoma tpch \
  -dbms StarRocks StarRocksS3 \
  -sf 3 \
  -xqr 2 \
  -nc 2 \
  -ne 1 \
  -nlp 8 \
  -xdt \
  -m \
  -ma \
  -ms 1 \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrocks_s3.log

report_result $? "TPC-H StarRocks vs StarRocksS3  sf=3"


#### SSB Shared-Nothing and Shared-Data (Example-StarRocks.md)
# -dbms StarRocks StarRocksS3   shared-nothing and shared-data
# -sf 3                         scaling factor (controls database size in GB)
# -xqr 2                        run each query twice in a row (shared-data: 2nd run reads from the cache)
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep
# -nlp 8                        number of data loader pods
# -xdt                          also measure data transfer volume per query
# -m                            hardware metrics of the SUT
# -ma                           application metrics (S3 counters of StarRocks)
# -ms 1                         one DBMS at a time, so that they do not compete for the node
# -lc 16                        CPU limit for the SUT container
# -lr 64Gi                      RAM limit for the SUT container
# -rc 16                        CPU requested for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rsr                          delete any existing PVC (and bucket) for the SUT before starting
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class for persistent volumes
# -rnn $BEXHOMA_NODE_SUT
# -rnl $BEXHOMA_NODE_LOAD
# -rnb $BEXHOMA_NODE_BENCHMARK
# -ks no                        remove the SUT at the end
bexhoma ssb \
  -dbms StarRocks StarRocksS3 \
  -sf 3 \
  -xqr 2 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -xdt \
  -m \
  -ma \
  -ms 1 \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_ssb_starrocks_s3.log

report_result $? "SSB StarRocks vs StarRocksS3  sf=3"


#### ClickBench Shared-Nothing and Shared-Data (Example-StarRocks.md)
# -dbms StarRocks StarRocksS3   shared-nothing and shared-data
# -xrows 10000000               load the first 10 million rows only
# -xqr 3                        run each query three times in a row
# -nlp 4                        number of data loader pods
# -xdt                          also measure data transfer volume per query
# -m                            hardware metrics of the SUT
# -ma                           application metrics (S3 counters of StarRocks)
# -ms 1                         one DBMS at a time, so that they do not compete for the node
# -lc 16                        CPU limit for the SUT container
# -lr 64Gi                      RAM limit for the SUT container
# -rc 16                        CPU requested for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rsr                          delete any existing PVC (and bucket) for the SUT before starting
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class for persistent volumes
# -rnn $BEXHOMA_NODE_SUT
# -rnl $BEXHOMA_NODE_LOAD
# -rnb $BEXHOMA_NODE_BENCHMARK
# -ks no                        remove the SUT at the end
bexhoma clickbench \
  -dbms StarRocks StarRocksS3 \
  -xrows 10000000 \
  -xqr 3 \
  -nlp 4 \
  -xdt \
  -m \
  -ma \
  -ms 1 \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_clickbench_starrocks_s3.log

report_result $? "ClickBench StarRocks vs StarRocksS3  10M rows"


#### TPC-H Shared-Data without Cache (Example-StarRocks.md)
# -dbms StarRocksS3             shared-data
# -sf 3                         scaling factor (controls database size in GB)
# -xqr 2                        run each query twice in a row
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep
# -nlp 8                        number of data loader pods
# --set 'deployment[bexhoma-deployment-starrocks-s3].container[dbms].env.BEXHOMA_S3_CACHE_SIZE=0' size of the local cache; 0: no cache
# -xdt                          also measure data transfer volume per query
# -m                            hardware metrics of the SUT
# -ma                           application metrics (S3 counters of StarRocks)
# -ms 1                         one DBMS at a time, so that they do not compete for the node
# -lc 16                        CPU limit for the SUT container
# -lr 64Gi                      RAM limit for the SUT container
# -rc 16                        CPU requested for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rsr                          delete any existing PVC (and bucket) for the SUT before starting
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class for persistent volumes
# -rnn $BEXHOMA_NODE_SUT
# -rnl $BEXHOMA_NODE_LOAD
# -rnb $BEXHOMA_NODE_BENCHMARK
# -ks no                        remove the SUT at the end
bexhoma tpch \
  -dbms StarRocksS3 \
  -sf 3 \
  -xqr 2 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  --set 'deployment[bexhoma-deployment-starrocks-s3].container[dbms].env.BEXHOMA_S3_CACHE_SIZE=0' \
  -xdt \
  -m \
  -ma \
  -ms 1 \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrocks_s3_nocache.log

report_result $? "TPC-H StarRocksS3 without cache  sf=3"


#### TPC-H Shared-Data Cluster (Example-StarRocks.md)
# -dbms StarRocksCluster StarRocksClusterS3 shared-nothing and shared-data cluster
# -sf 3                         scaling factor (controls database size in GB)
# -xqr 2                        run each query twice in a row (shared-data: 2nd run reads from the cache)
# -nc 2                         repetitions: 2nd run restarts the SUT on the same volume and bucket, with an empty cache
# -ne 1                         parallel client counts to sweep
# -nlp 8                        number of data loader pods
# -nw 3                         number of workers (backends or compute nodes)
# -xdt                          also measure data transfer volume per query
# -m                            hardware metrics of the SUT
# -ma                           application metrics (S3 counters of StarRocks)
# -ms 1                         one DBMS at a time, so that they do not compete for the node
# -lc 16                        CPU limit for the SUT container
# -lr 64Gi                      RAM limit for the SUT container
# -rc 16                        CPU requested for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rsr                          delete any existing PVC (and bucket) for the SUT before starting
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class for persistent volumes
# -rnn $BEXHOMA_NODE_SUT
# -rnl $BEXHOMA_NODE_LOAD
# -rnb $BEXHOMA_NODE_BENCHMARK
# -rnw $BEXHOMA_NODES_WORKER    schedule frontend and workers on these nodes, one pod per node
# -ks no                        remove the SUT at the end
bexhoma tpch \
  -dbms StarRocksCluster StarRocksClusterS3 \
  -sf 3 \
  -xqr 2 \
  -nc 2 \
  -ne 1 \
  -nlp 8 \
  -nw 3 \
  -xdt \
  -m \
  -ma \
  -ms 1 \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrocksclusters3.log

report_result $? "TPC-H StarRocksCluster vs StarRocksClusterS3  sf=3  nw=3"


#### TPC-H Shared-Data Cluster, same Bucket with 2 Compute Nodes (Example-StarRocks.md)
# -dbms StarRocksClusterS3      shared-data cluster
# -sf 3                         scaling factor (controls database size in GB)
# -xqr 2                        run each query twice in a row (shared-data: 2nd run reads from the cache)
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep
# -nlp 8                        number of data loader pods
# -nw 2                         number of workers (backends or compute nodes): the bucket was loaded with 3
# -xdt                          also measure data transfer volume per query
# -m                            hardware metrics of the SUT
# -ma                           application metrics (S3 counters of StarRocks)
# -ms 1                         one DBMS at a time, so that they do not compete for the node
# -lc 16                        CPU limit for the SUT container
# -lr 64Gi                      RAM limit for the SUT container
# -rc 16                        CPU requested for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class for persistent volumes
# -rnn $BEXHOMA_NODE_SUT
# -rnl $BEXHOMA_NODE_LOAD
# -rnb $BEXHOMA_NODE_BENCHMARK
# -rnw $BEXHOMA_NODES_WORKER    schedule frontend and workers on these nodes, one pod per node
# -ks no                        remove the SUT at the end
bexhoma tpch \
  -dbms StarRocksClusterS3 \
  -sf 3 \
  -xqr 2 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -nw 2 \
  -xdt \
  -m \
  -ma \
  -ms 1 \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrocksclusters3_nw2.log

report_result $? "TPC-H StarRocksClusterS3 on the bucket of the run before  sf=3  nw=2"


#### TPC-H Shared-Data Cluster without Cache (Example-StarRocks.md)
# -dbms StarRocksClusterS3      shared-data cluster
# -sf 3                         scaling factor (controls database size in GB)
# -xqr 2                        run each query twice in a row
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep
# -nlp 8                        number of data loader pods
# -nw 3                         number of workers (backends or compute nodes)
# --set 'statefulset[bexhoma-worker].container[dbms].env.BEXHOMA_S3_CACHE_SIZE=0' size of the local cache; 0: no cache
# -xdt                          also measure data transfer volume per query
# -m                            hardware metrics of the SUT
# -ma                           application metrics (S3 counters of StarRocks)
# -ms 1                         one DBMS at a time, so that they do not compete for the node
# -lc 16                        CPU limit for the SUT container
# -lr 64Gi                      RAM limit for the SUT container
# -rc 16                        CPU requested for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rsr                          delete any existing PVC (and bucket) for the SUT before starting
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class for persistent volumes
# -rnn $BEXHOMA_NODE_SUT
# -rnl $BEXHOMA_NODE_LOAD
# -rnb $BEXHOMA_NODE_BENCHMARK
# -rnw $BEXHOMA_NODES_WORKER    schedule frontend and workers on these nodes, one pod per node
# -ks no                        remove the SUT at the end
bexhoma tpch \
  -dbms StarRocksClusterS3 \
  -sf 3 \
  -xqr 2 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -nw 3 \
  --set 'statefulset[bexhoma-worker].container[dbms].env.BEXHOMA_S3_CACHE_SIZE=0' \
  -xdt \
  -m \
  -ma \
  -ms 1 \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrocksclusters3_nocache.log

report_result $? "TPC-H StarRocksClusterS3 without cache  sf=3  nw=3"


#### SSB Shared-Data Cluster (Example-StarRocks.md)
# -dbms StarRocksCluster StarRocksClusterS3 shared-nothing and shared-data cluster
# -sf 3                         scaling factor (controls database size in GB)
# -xqr 2                        run each query twice in a row (shared-data: 2nd run reads from the cache)
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep
# -nlp 8                        number of data loader pods
# -nw 3                         number of workers (backends or compute nodes)
# -xdt                          also measure data transfer volume per query
# -m                            hardware metrics of the SUT
# -ma                           application metrics (S3 counters of StarRocks)
# -ms 1                         one DBMS at a time, so that they do not compete for the node
# -lc 16                        CPU limit for the SUT container
# -lr 64Gi                      RAM limit for the SUT container
# -rc 16                        CPU requested for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rsr                          delete any existing PVC (and bucket) for the SUT before starting
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class for persistent volumes
# -rnn $BEXHOMA_NODE_SUT
# -rnl $BEXHOMA_NODE_LOAD
# -rnb $BEXHOMA_NODE_BENCHMARK
# -rnw $BEXHOMA_NODES_WORKER    schedule frontend and workers on these nodes, one pod per node
# -ks no                        remove the SUT at the end
bexhoma ssb \
  -dbms StarRocksCluster StarRocksClusterS3 \
  -sf 3 \
  -xqr 2 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -nw 3 \
  -xdt \
  -m \
  -ma \
  -ms 1 \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_ssb_starrocksclusters3.log

report_result $? "SSB StarRocksCluster vs StarRocksClusterS3  sf=3  nw=3"


#### ClickBench Shared-Data Cluster (Example-StarRocks.md)
# -dbms StarRocksCluster StarRocksClusterS3 shared-nothing and shared-data cluster
# -xrows 10000000               load the first 10 million rows only
# -xqr 3                        run each query three times in a row
# -nlp 4                        number of data loader pods
# -nw 3                         number of workers (backends or compute nodes)
# -xdt                          also measure data transfer volume per query
# -m                            hardware metrics of the SUT
# -ma                           application metrics (S3 counters of StarRocks)
# -ms 1                         one DBMS at a time, so that they do not compete for the node
# -lc 16                        CPU limit for the SUT container
# -lr 64Gi                      RAM limit for the SUT container
# -rc 16                        CPU requested for the SUT container
# -rr 64Gi                      RAM requested for the SUT container
# -rsr                          delete any existing PVC (and bucket) for the SUT before starting
# -rss 50Gi                     size of the persistent volume claim
# -rst $BEXHOMA_STORAGE_CLASS   storage class for persistent volumes
# -rnn $BEXHOMA_NODE_SUT
# -rnl $BEXHOMA_NODE_LOAD
# -rnb $BEXHOMA_NODE_BENCHMARK
# -rnw $BEXHOMA_NODES_WORKER    schedule frontend and workers on these nodes, one pod per node
# -ks no                        remove the SUT at the end
bexhoma clickbench \
  -dbms StarRocksCluster StarRocksClusterS3 \
  -xrows 10000000 \
  -xqr 3 \
  -nlp 4 \
  -nw 3 \
  -xdt \
  -m \
  -ma \
  -ms 1 \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_clickbench_starrocksclusters3.log

report_result $? "ClickBench StarRocksCluster vs StarRocksClusterS3  10M rows  nw=3"


###########################################
############## Clean Folder ###############
###########################################


report_total
clean_logs
