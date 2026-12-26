#!/bin/bash
# Generates documentation summaries for ClickHouse experiments.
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


# Main example: TPC-H on ClickHouse, quick, without monitoring
# -dbms ClickHouse              DBMS under test
# -sf 1                         scaling factor (controls database size in GB)
# -nc 1                         number of repeated runs per configuration (2nd run: data survives the SUT restart)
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
  -dbms ClickHouse \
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
  run &>$LOG_DIR/docs_tpch_clickhouse.log

report_result $? "TPC-H ClickHouse  sf=1"


####################################################
#### Monitoring ####################################
####################################################


# Monitoring: TPC-H on ClickHouse at SF 10 with application metrics, at least 1 minute of benchmarking
# -dbms ClickHouse              DBMS under test
# -sf 10                        scaling factor (controls database size in GB)
# -xqr 10                       repeat each query 10 times, so the benchmarking phase lasts long enough for monitoring
# -nc 1                         number of repeated runs per configuration (2nd run: data survives the SUT restart)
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
  -dbms ClickHouse \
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
  run &>$LOG_DIR/docs_tpch_clickhouse_monitoring.log

report_result $? "TPC-H ClickHouse monitoring  sf=10"


####################################################
#### Persistent Storage ############################
####################################################


# Persistent storage: TPC-H on ClickHouse, the second run finds the data on the volume
# -dbms ClickHouse              DBMS under test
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
  -dbms ClickHouse \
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
  run &>$LOG_DIR/docs_tpch_clickhouse_storage.log

report_result $? "TPC-H ClickHouse  sf=10  nc=2"


####################################################
#### Variants ######################################
####################################################


# Variant cluster: TPC-H on ClickHouseCluster with 3 shards
# -dbms ClickHouseCluster       DBMS under test
# -sf 10                        scaling factor (controls database size in GB)
# -nc 2                         number of repeated runs per configuration (2nd run: data survives the SUT restart)
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -nw 3                         number of worker nodes (shards)
# -xdt                          also measure data transfer volume per query
# -m                            collect SUT resource metrics
# -ma                           collect application-level metrics
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lc 16                        CPU limit for the SUT container and each worker
# -lr 64Gi                      RAM limit for the SUT container and each worker
# -rc 16                        CPU requested for the SUT container and each worker
# -rr 64Gi                      RAM requested for the SUT container and each worker
# -rsr                          delete any existing PVC for the SUT before starting
# -rss 50Gi                     size of the persistent volume claims
# -rst $BEXHOMA_STORAGE_CLASS   storage class for persistent volumes
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -rnw $BEXHOMA_NODES_WORKER    schedule worker pods on these nodes (joined by '+')
# -ks no                        remove the SUT at the end
bexhoma tpch \
  -dbms ClickHouseCluster \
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
  run &>$LOG_DIR/docs_tpch_clickhouse_cluster.log

report_result $? "TPC-H ClickHouseCluster  sf=10  nw=3  nc=2"


# Variant Keeper ensemble: TPC-H on ClickHouseKeeper with 3 shards, the Keeper runs on all 3
# -dbms ClickHouseKeeper        DBMS under test
# -sf 10                        scaling factor (controls database size in GB)
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -nw 3                         number of worker nodes (shards)
# -xdt                          also measure data transfer volume per query
# -m                            collect SUT resource metrics
# -ma                           collect application-level metrics
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lc 16                        CPU limit for the SUT container and each worker
# -lr 64Gi                      RAM limit for the SUT container and each worker
# -rc 16                        CPU requested for the SUT container and each worker
# -rr 64Gi                      RAM requested for the SUT container and each worker
# -rsr                          delete any existing PVC for the SUT before starting
# -rss 50Gi                     size of the persistent volume claims
# -rst $BEXHOMA_STORAGE_CLASS   storage class for persistent volumes
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -rnw $BEXHOMA_NODES_WORKER    schedule worker pods on these nodes (joined by '+')
# -ks no                        remove the SUT at the end
bexhoma tpch \
  -dbms ClickHouseKeeper \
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
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_tpch_clickhouse_cluster_keeper.log

report_result $? "TPC-H ClickHouseKeeper  sf=10  nw=3"


####################################################
#### TPC-DS ########################################
####################################################


# TPC-DS on ClickHouse
# -dbms ClickHouse              DBMS under test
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
  -dbms ClickHouse \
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
  run &>$LOG_DIR/docs_tpcds_clickhouse.log

report_result $? "TPC-DS ClickHouse  sf=3"


# TPC-DS on ClickHouseCluster with 3 shards
# -dbms ClickHouseCluster       DBMS under test
# -sf 3                         scaling factor (controls database size in GB)
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -nw 3                         number of worker nodes (shards)
# -xdt                          also measure data transfer volume per query
# -m                            collect SUT resource metrics
# -ma                           collect application-level metrics
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lc 16                        CPU limit for the SUT container and each worker
# -lr 64Gi                      RAM limit for the SUT container and each worker
# -rc 16                        CPU requested for the SUT container and each worker
# -rr 64Gi                      RAM requested for the SUT container and each worker
# -rsr                          delete any existing PVC for the SUT before starting
# -rss 50Gi                     size of the persistent volume claims
# -rst $BEXHOMA_STORAGE_CLASS   storage class for persistent volumes
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -rnw $BEXHOMA_NODES_WORKER    schedule worker pods on these nodes (joined by '+')
# -ks no                        remove the SUT at the end
bexhoma tpcds \
  -dbms ClickHouseCluster \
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
  run &>$LOG_DIR/docs_tpcds_clickhouse_cluster.log

report_result $? "TPC-DS ClickHouseCluster  sf=3  nw=3"


# TPC-DS on ClickHouseKeeper with 3 shards, the Keeper runs on all 3
# -dbms ClickHouseKeeper        DBMS under test
# -sf 3                         scaling factor (controls database size in GB)
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep (comma-separated)
# -nlp 8                        number of data loader pods
# -nw 3                         number of worker nodes (shards)
# -xdt                          also measure data transfer volume per query
# -m                            collect SUT resource metrics
# -ma                           collect application-level metrics
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lc 16                        CPU limit for the SUT container and each worker
# -lr 64Gi                      RAM limit for the SUT container and each worker
# -rc 16                        CPU requested for the SUT container and each worker
# -rr 64Gi                      RAM requested for the SUT container and each worker
# -rsr                          delete any existing PVC for the SUT before starting
# -rss 50Gi                     size of the persistent volume claims
# -rst $BEXHOMA_STORAGE_CLASS   storage class for persistent volumes
# -rnn $BEXHOMA_NODE_SUT        schedule SUT pod on this node
# -rnl $BEXHOMA_NODE_LOAD       schedule loader pods on this node
# -rnb $BEXHOMA_NODE_BENCHMARK  schedule benchmarker pods on this node
# -rnw $BEXHOMA_NODES_WORKER    schedule worker pods on these nodes (joined by '+')
# -ks no                        remove the SUT at the end
bexhoma tpcds \
  -dbms ClickHouseKeeper \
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
  run &>$LOG_DIR/docs_tpcds_clickhouse_cluster_keeper.log

report_result $? "TPC-DS ClickHouseKeeper  sf=3  nw=3"


####################################################
#### Refresh Stream ################################
####################################################


#### TPC-H Refresh Stream (Example-ClickHouse.md)
# TPC-H with a refresh stream on ClickHouse: 3 query streams and one RF1/RF2 stream in parallel
# -dbms ClickHouse              DBMS under test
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
# -rnn $BEXHOMA_NODE_SUT
# -rnl $BEXHOMA_NODE_LOAD
# -rnb $BEXHOMA_NODE_BENCHMARK
# -ks no                        remove the SUT at the end
bexhoma tpch \
  -dbms ClickHouse \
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
  run &>$LOG_DIR/docs_tpch_clickhouse_refresh.log

report_result $? "TPC-H ClickHouse refresh  sf=1  ne=3"


#### TPC-H Refresh Stream on ClickHouseCluster (Example-ClickHouse.md)
# TPC-H with a refresh stream on ClickHouseCluster with 3 shards: RF1 inserts through the Distributed tables, RF2 deletes on the shards
# -dbms ClickHouseCluster       DBMS under test
# -sf 1                         scaling factor (controls database size in GB)
# -ne 3                         parallel query streams
# -xrs 3                        refresh stream: apply 3 RF1+RF2 pairs per benchmarking round, in parallel with the query streams
# -nlp 8                        number of data loader pods
# -nw 3                         number of worker nodes (shards)
# -ms $BEXHOMA_MS               max simultaneous DBMS configurations
# -lc 16                        CPU limit for the SUT container and each worker
# -lr 64Gi                      RAM limit for the SUT container and each worker
# -rc 16                        CPU requested for the SUT container and each worker
# -rr 64Gi                      RAM requested for the SUT container and each worker
# -rsr                          delete any existing PVC for the SUT before starting
# -rss 50Gi                     size of the persistent volume claims
# -rst $BEXHOMA_STORAGE_CLASS   storage class for persistent volumes
# -rnn $BEXHOMA_NODE_SUT
# -rnl $BEXHOMA_NODE_LOAD
# -rnb $BEXHOMA_NODE_BENCHMARK
# -rnw $BEXHOMA_NODES_WORKER    schedule worker pods on these nodes (joined by '+')
# -ks no                        remove the SUT at the end
bexhoma tpch \
  -dbms ClickHouseCluster \
  -sf 1 \
  -ne 3 \
  -xrs 3 \
  -nlp 8 \
  -nw 3 \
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
  run &>$LOG_DIR/docs_tpch_clickhouse_cluster_refresh.log

report_result $? "TPC-H ClickHouseCluster refresh  sf=1  nw=3  ne=3"


#### TPC-H on Local Storage and on an S3 Disk (Example-ClickHouse.md)
# -dbms ClickHouse ClickHouseS3 local storage and S3 disk
# -sf 3                         scaling factor (controls database size in GB)
# -xqr 2                        run each query twice in a row (S3 disk: 2nd run reads from the cache)
# -nc 2                         repetitions: 2nd run restarts the SUT on the same volume and bucket, with an empty cache
# -ne 1                         parallel client counts to sweep
# -nlp 8                        number of data loader pods
# -xdt                          also measure data transfer volume per query
# -m                            hardware metrics of the SUT
# -ma                           application metrics (S3 counters of ClickHouse)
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
  -dbms ClickHouse ClickHouseS3 \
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
  run &>$LOG_DIR/docs_tpch_clickhouse_s3.log

report_result $? "TPC-H ClickHouse vs ClickHouseS3  sf=3"


#### SSB on Local Storage and on an S3 Disk (Example-ClickHouse.md)
# -dbms ClickHouse ClickHouseS3 local storage and S3 disk
# -sf 3                         scaling factor (controls database size in GB)
# -xqr 2                        run each query twice in a row (S3 disk: 2nd run reads from the cache)
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep
# -nlp 8                        number of data loader pods
# -xdt                          also measure data transfer volume per query
# -m                            hardware metrics of the SUT
# -ma                           application metrics (S3 counters of ClickHouse)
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
  -dbms ClickHouse ClickHouseS3 \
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
  run &>$LOG_DIR/docs_ssb_clickhouse_s3.log

report_result $? "SSB ClickHouse vs ClickHouseS3  sf=3"


#### ClickBench on Local Storage and on an S3 Disk (Example-ClickHouse.md)
# -dbms ClickHouse ClickHouseS3 local storage and S3 disk
# -xrows 10000000               load the first 10 million rows only
# -xqr 3                        run each query three times in a row
# -nlp 4                        number of data loader pods
# -xdt                          also measure data transfer volume per query
# -m                            hardware metrics of the SUT
# -ma                           application metrics (S3 counters of ClickHouse)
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
  -dbms ClickHouse ClickHouseS3 \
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
  run &>$LOG_DIR/docs_clickbench_clickhouse_s3.log

report_result $? "ClickBench ClickHouse vs ClickHouseS3  10M rows"


#### TPC-H on an S3 Disk without Cache (Example-ClickHouse.md)
# -dbms ClickHouseS3            S3 disk
# -sf 3                         scaling factor (controls database size in GB)
# -xqr 2                        run each query twice in a row
# -nc 1                         number of repeated runs per configuration
# -ne 1                         parallel client counts to sweep
# -nlp 8                        number of data loader pods
# --set 'deployment[bexhoma-deployment-clickhouse-s3].container[dbms].env.BEXHOMA_S3_CACHE_SIZE=0' size of the cache of the S3 disk; 0: no cache
# -xdt                          also measure data transfer volume per query
# -m                            hardware metrics of the SUT
# -ma                           application metrics (S3 counters of ClickHouse)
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
  -dbms ClickHouseS3 \
  -sf 3 \
  -xqr 2 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  --set 'deployment[bexhoma-deployment-clickhouse-s3].container[dbms].env.BEXHOMA_S3_CACHE_SIZE=0' \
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
  run &>$LOG_DIR/docs_tpch_clickhouse_s3_nocache.log

report_result $? "TPC-H ClickHouseS3 without cache  sf=3"


###########################################
############## Clean Folder ###############
###########################################


report_total
clean_logs
