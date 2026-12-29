#Requires -Version 5.1
# Generates documentation summaries for StarRocks experiments.
#
# Runs a parameterised sequence of bexhoma experiments, waits for each to
# complete, writes logs, and extracts summaries into separate files.
#
# Author: Patrick K. Erdelt
# Copyright (C) 2026 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.

. .\scripts\testfunctions.ps1




####################################################
#### Main Example #################################
####################################################


# Main example: TPC-H on StarRocks, quick, without monitoring
bexhoma tpch `
  -dbms StarRocks               <# DBMS under test #> `
  -sf 1                         <# scaling factor (controls database size in GB) #> `
  -nc 1                         <# number of repeated runs per configuration #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 8                        <# number of data loader pods #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -ms $BEXHOMA_MS               <# max simultaneous DBMS configurations #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_starrocks.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H StarRocks  sf=1"



####################################################
#### Monitoring ###################################
####################################################


# Monitoring: TPC-H on StarRocks at SF 10 with application metrics, at least 1 minute of benchmarking
bexhoma tpch `
  -dbms StarRocks               <# DBMS under test #> `
  -sf 10                        <# scaling factor (controls database size in GB) #> `
  -xqr 10                       <# repeat each query 10 times, so the benchmarking phase lasts long enough for monitoring #> `
  -nc 1                         <# number of repeated runs per configuration #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 8                        <# number of data loader pods #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# collect SUT resource metrics #> `
  -ma                           <# collect application-level metrics #> `
  -ms $BEXHOMA_MS               <# max simultaneous DBMS configurations #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_starrocks_monitoring.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H StarRocks monitoring  sf=10"



####################################################
#### Persistent Storage ###########################
####################################################


# Persistent storage: TPC-H on StarRocks, the second run finds the data on the volume
bexhoma tpch `
  -dbms StarRocks               <# DBMS under test #> `
  -sf 10                        <# scaling factor (controls database size in GB) #> `
  -nc 2                         <# number of repeated runs per configuration (2nd run: data survives the SUT restart) #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 8                        <# number of data loader pods #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# collect SUT resource metrics #> `
  -ma                           <# collect application-level metrics #> `
  -ms $BEXHOMA_MS               <# max simultaneous DBMS configurations #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rsr                          <# delete any existing PVC for the SUT before starting #> `
  -rss 50Gi                     <# size of the persistent volume claim #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class for persistent volumes #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_starrocks_storage.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H StarRocks  sf=10  nc=2"



####################################################
#### Variants #####################################
####################################################


# Variant key model: TPC-H on Duplicate Key and on Primary Key tables, with a refresh stream (RF2 deletes)
bexhoma tpch `
  -dbms StarRocks               <# DBMS under test #> `
  -sf 1                         <# scaling factor (controls database size in GB) #> `
  -xddl table_type=duplicate,primary <# DDL parameter sweep: Duplicate Key and Primary Key tables #> `
  -ne 3                         <# parallel query streams #> `
  -xrs 3                        <# refresh stream: apply 3 RF1+RF2 pairs per benchmarking round, in parallel with the query streams #> `
  -nlp 8                        <# number of data loader pods #> `
  -ms $BEXHOMA_MS               <# max simultaneous DBMS configurations #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rss 50Gi                     <# size of the persistent volume claim #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_starrocks_ddl.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H StarRocks table_type  sf=1  ne=3  xrs=3"



####################################################
#### TPC-DS #######################################
####################################################


# TPC-DS on StarRocks
bexhoma tpcds `
  -dbms StarRocks               <# DBMS under test #> `
  -sf 3                         <# scaling factor (controls database size in GB) #> `
  -nc 1                         <# number of repeated runs per configuration #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 8                        <# number of data loader pods #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# collect SUT resource metrics #> `
  -ma                           <# collect application-level metrics #> `
  -ms $BEXHOMA_MS               <# max simultaneous DBMS configurations #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rsr                          <# delete any existing PVC for the SUT before starting #> `
  -rss 50Gi                     <# size of the persistent volume claim #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class for persistent volumes #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_tpcds_starrocks.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-DS StarRocks  sf=3"



####################################################
#### SSB ##########################################
####################################################


# SSB on StarRocks, star schema
bexhoma ssb `
  -dbms StarRocks               <# DBMS under test #> `
  -sf 10                        <# scaling factor (controls database size in GB) #> `
  -nc 1                         <# number of repeated runs per configuration #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 8                        <# number of data loader pods #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# collect SUT resource metrics #> `
  -ma                           <# collect application-level metrics #> `
  -ms $BEXHOMA_MS               <# max simultaneous DBMS configurations #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_ssb_starrocks.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "SSB StarRocks  sf=10"


# SSB on StarRocks, flat schema
bexhoma ssb `
  -dbms StarRocks               <# DBMS under test #> `
  -sf 10                        <# scaling factor (controls database size in GB) #> `
  -xsv flat                     <# denormalized schema lineorder_flat #> `
  -nc 1                         <# number of repeated runs per configuration #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 8                        <# number of data loader pods #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# collect SUT resource metrics #> `
  -ma                           <# collect application-level metrics #> `
  -ms $BEXHOMA_MS               <# max simultaneous DBMS configurations #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_ssb_starrocks_flat.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "SSB StarRocks flat  sf=10"



####################################################
#### Refresh Stream ###############################
####################################################


# TPC-H with a refresh stream on StarRocks: 3 query streams and one RF1/RF2 stream in parallel
bexhoma tpch `
  -dbms StarRocks               <# DBMS under test #> `
  -sf 1                         <# scaling factor (controls database size in GB) #> `
  -ne 3                         <# parallel query streams #> `
  -xrs 3                        <# refresh stream: apply 3 RF1+RF2 pairs per benchmarking round, in parallel with the query streams #> `
  -nlp 8                        <# number of data loader pods #> `
  -ms $BEXHOMA_MS               <# max simultaneous DBMS configurations #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rss 50Gi                     <# size of the persistent volume claim #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_starrocks_refresh.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H StarRocks refresh  sf=1  ne=3"



####################################################
#### Cluster ######################################
####################################################


# TPC-H on StarRocksCluster: 3 backends, the second run finds the data on the volumes
bexhoma tpch `
  -dbms StarRocksCluster        <# DBMS under test: one frontend and -nw backends #> `
  -sf 10                        <# scaling factor (controls database size in GB) #> `
  -nc 2                         <# number of repeated runs per configuration (2nd run: data survives the SUT restart) #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 8                        <# number of data loader pods #> `
  -nw 3                         <# number of backends (workers) #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# collect SUT resource metrics #> `
  -ma                           <# collect application-level metrics #> `
  -ms $BEXHOMA_MS               <# max simultaneous DBMS configurations #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rsr                          <# delete any existing PVC for the SUT before starting #> `
  -rss 50Gi                     <# size of the persistent volume claim #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class for persistent volumes #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  -rnw $BEXHOMA_NODES_WORKER    <# schedule frontend and backends on these nodes, one pod per node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_starrockscluster.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H StarRocksCluster  sf=10  nw=3  nc=2"


# TPC-H on StarRocksCluster: 1 and 3 copies of each tablet on 3 backends
bexhoma tpch `
  -dbms StarRocksCluster        <# DBMS under test: one frontend and -nw backends #> `
  -sf 10                        <# scaling factor (controls database size in GB) #> `
  -xddl replication_num=1,3     <# DDL parameter sweep: 1 and 3 copies of each tablet #> `
  -nc 1                         <# number of repeated runs per configuration #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 8                        <# number of data loader pods #> `
  -nw 3                         <# number of backends (workers) #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -ms $BEXHOMA_MS               <# max simultaneous DBMS configurations #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  -rnw $BEXHOMA_NODES_WORKER    <# schedule frontend and backends on these nodes, one pod per node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_starrockscluster_copies.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H StarRocksCluster replication_num  sf=10  nw=3"


# TPC-DS on StarRocksCluster: 3 backends
bexhoma tpcds `
  -dbms StarRocksCluster        <# DBMS under test: one frontend and -nw backends #> `
  -sf 3                         <# scaling factor (controls database size in GB) #> `
  -nc 1                         <# number of repeated runs per configuration #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 8                        <# number of data loader pods #> `
  -nw 3                         <# number of backends (workers) #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# collect SUT resource metrics #> `
  -ma                           <# collect application-level metrics #> `
  -ms $BEXHOMA_MS               <# max simultaneous DBMS configurations #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rsr                          <# delete any existing PVC for the SUT before starting #> `
  -rss 50Gi                     <# size of the persistent volume claim #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class for persistent volumes #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  -rnw $BEXHOMA_NODES_WORKER    <# schedule frontend and backends on these nodes, one pod per node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_tpcds_starrockscluster.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-DS StarRocksCluster  sf=3  nw=3"


# SSB on StarRocksCluster: 3 backends, star schema
bexhoma ssb `
  -dbms StarRocksCluster        <# DBMS under test: one frontend and -nw backends #> `
  -sf 10                        <# scaling factor (controls database size in GB) #> `
  -nc 1                         <# number of repeated runs per configuration #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 8                        <# number of data loader pods #> `
  -nw 3                         <# number of backends (workers) #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# collect SUT resource metrics #> `
  -ma                           <# collect application-level metrics #> `
  -ms $BEXHOMA_MS               <# max simultaneous DBMS configurations #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  -rnw $BEXHOMA_NODES_WORKER    <# schedule frontend and backends on these nodes, one pod per node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_ssb_starrockscluster.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "SSB StarRocksCluster  sf=10  nw=3"


#### TPC-H Shared-Nothing and Shared-Data (Example-StarRocks.md)
bexhoma tpch `
  -dbms StarRocks StarRocksS3   <# shared-nothing and shared-data #> `
  -sf 3                         <# scaling factor (controls database size in GB) #> `
  -xqr 2                        <# run each query twice in a row (shared-data: 2nd run reads from the cache) #> `
  -nc 2                         <# repetitions: 2nd run restarts the SUT on the same volume and bucket, with an empty cache #> `
  -ne 1                         <# parallel client counts to sweep #> `
  -nlp 8                        <# number of data loader pods #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# hardware metrics of the SUT #> `
  -ma                           <# application metrics (S3 counters of StarRocks) #> `
  -ms 1                         <# one DBMS at a time, so that they do not compete for the node #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rsr                          <# delete any existing PVC (and bucket) for the SUT before starting #> `
  -rss 50Gi                     <# size of the persistent volume claim #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class for persistent volumes #> `
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_starrocks_s3.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H StarRocks vs StarRocksS3  sf=3"


#### SSB Shared-Nothing and Shared-Data (Example-StarRocks.md)
bexhoma ssb `
  -dbms StarRocks StarRocksS3   <# shared-nothing and shared-data #> `
  -sf 3                         <# scaling factor (controls database size in GB) #> `
  -xqr 2                        <# run each query twice in a row (shared-data: 2nd run reads from the cache) #> `
  -nc 1                         <# number of repeated runs per configuration #> `
  -ne 1                         <# parallel client counts to sweep #> `
  -nlp 8                        <# number of data loader pods #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# hardware metrics of the SUT #> `
  -ma                           <# application metrics (S3 counters of StarRocks) #> `
  -ms 1                         <# one DBMS at a time, so that they do not compete for the node #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rsr                          <# delete any existing PVC (and bucket) for the SUT before starting #> `
  -rss 50Gi                     <# size of the persistent volume claim #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class for persistent volumes #> `
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_ssb_starrocks_s3.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "SSB StarRocks vs StarRocksS3  sf=3"


#### ClickBench Shared-Nothing and Shared-Data (Example-StarRocks.md)
bexhoma clickbench `
  -dbms StarRocks StarRocksS3   <# shared-nothing and shared-data #> `
  -xrows 10000000               <# load the first 10 million rows only #> `
  -xqr 3                        <# run each query three times in a row #> `
  -nlp 4                        <# number of data loader pods #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# hardware metrics of the SUT #> `
  -ma                           <# application metrics (S3 counters of StarRocks) #> `
  -ms 1                         <# one DBMS at a time, so that they do not compete for the node #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rsr                          <# delete any existing PVC (and bucket) for the SUT before starting #> `
  -rss 50Gi                     <# size of the persistent volume claim #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class for persistent volumes #> `
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_clickbench_starrocks_s3.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "ClickBench StarRocks vs StarRocksS3  10M rows"


#### TPC-H Shared-Data without Cache (Example-StarRocks.md)
bexhoma tpch `
  -dbms StarRocksS3             <# shared-data #> `
  -sf 3                         <# scaling factor (controls database size in GB) #> `
  -xqr 2                        <# run each query twice in a row #> `
  -nc 1                         <# number of repeated runs per configuration #> `
  -ne 1                         <# parallel client counts to sweep #> `
  -nlp 8                        <# number of data loader pods #> `
  --set 'deployment[bexhoma-deployment-starrocks-s3].container[dbms].env.BEXHOMA_S3_CACHE_SIZE=0' <# size of the local cache; 0: no cache #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# hardware metrics of the SUT #> `
  -ma                           <# application metrics (S3 counters of StarRocks) #> `
  -ms 1                         <# one DBMS at a time, so that they do not compete for the node #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rsr                          <# delete any existing PVC (and bucket) for the SUT before starting #> `
  -rss 50Gi                     <# size of the persistent volume claim #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class for persistent volumes #> `
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_starrocks_s3_nocache.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H StarRocksS3 without cache  sf=3"


#### TPC-H Shared-Data Cluster (Example-StarRocks.md)
bexhoma tpch `
  -dbms StarRocksCluster StarRocksClusterS3 <# shared-nothing and shared-data cluster #> `
  -sf 3                         <# scaling factor (controls database size in GB) #> `
  -xqr 2                        <# run each query twice in a row (shared-data: 2nd run reads from the cache) #> `
  -nc 2                         <# repetitions: 2nd run restarts the SUT on the same volume and bucket, with an empty cache #> `
  -ne 1                         <# parallel client counts to sweep #> `
  -nlp 8                        <# number of data loader pods #> `
  -nw 3                         <# number of workers (backends or compute nodes) #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# hardware metrics of the SUT #> `
  -ma                           <# application metrics (S3 counters of StarRocks) #> `
  -ms 1                         <# one DBMS at a time, so that they do not compete for the node #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rsr                          <# delete any existing PVC (and bucket) for the SUT before starting #> `
  -rss 50Gi                     <# size of the persistent volume claim #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class for persistent volumes #> `
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK `
  -rnw $BEXHOMA_NODES_WORKER    <# schedule frontend and workers on these nodes, one pod per node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_starrocksclusters3.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H StarRocksCluster vs StarRocksClusterS3  sf=3  nw=3"


#### TPC-H Shared-Data Cluster, same Bucket with 2 Compute Nodes (Example-StarRocks.md)
bexhoma tpch `
  -dbms StarRocksClusterS3      <# shared-data cluster #> `
  -sf 3                         <# scaling factor (controls database size in GB) #> `
  -xqr 2                        <# run each query twice in a row (shared-data: 2nd run reads from the cache) #> `
  -nc 1                         <# number of repeated runs per configuration #> `
  -ne 1                         <# parallel client counts to sweep #> `
  -nlp 8                        <# number of data loader pods #> `
  -nw 2                         <# number of workers (backends or compute nodes): the bucket was loaded with 3 #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# hardware metrics of the SUT #> `
  -ma                           <# application metrics (S3 counters of StarRocks) #> `
  -ms 1                         <# one DBMS at a time, so that they do not compete for the node #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rss 50Gi                     <# size of the persistent volume claim #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class for persistent volumes #> `
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK `
  -rnw $BEXHOMA_NODES_WORKER    <# schedule frontend and workers on these nodes, one pod per node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_starrocksclusters3_nw2.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H StarRocksClusterS3 on the bucket of the run before  sf=3  nw=2"


#### TPC-H Shared-Data Cluster without Cache (Example-StarRocks.md)
bexhoma tpch `
  -dbms StarRocksClusterS3      <# shared-data cluster #> `
  -sf 3                         <# scaling factor (controls database size in GB) #> `
  -xqr 2                        <# run each query twice in a row #> `
  -nc 1                         <# number of repeated runs per configuration #> `
  -ne 1                         <# parallel client counts to sweep #> `
  -nlp 8                        <# number of data loader pods #> `
  -nw 3                         <# number of workers (backends or compute nodes) #> `
  --set 'statefulset[bexhoma-worker].container[dbms].env.BEXHOMA_S3_CACHE_SIZE=0' <# size of the local cache; 0: no cache #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# hardware metrics of the SUT #> `
  -ma                           <# application metrics (S3 counters of StarRocks) #> `
  -ms 1                         <# one DBMS at a time, so that they do not compete for the node #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rsr                          <# delete any existing PVC (and bucket) for the SUT before starting #> `
  -rss 50Gi                     <# size of the persistent volume claim #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class for persistent volumes #> `
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK `
  -rnw $BEXHOMA_NODES_WORKER    <# schedule frontend and workers on these nodes, one pod per node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_starrocksclusters3_nocache.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H StarRocksClusterS3 without cache  sf=3  nw=3"


#### SSB Shared-Data Cluster (Example-StarRocks.md)
bexhoma ssb `
  -dbms StarRocksCluster StarRocksClusterS3 <# shared-nothing and shared-data cluster #> `
  -sf 3                         <# scaling factor (controls database size in GB) #> `
  -xqr 2                        <# run each query twice in a row (shared-data: 2nd run reads from the cache) #> `
  -nc 1                         <# number of repeated runs per configuration #> `
  -ne 1                         <# parallel client counts to sweep #> `
  -nlp 8                        <# number of data loader pods #> `
  -nw 3                         <# number of workers (backends or compute nodes) #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# hardware metrics of the SUT #> `
  -ma                           <# application metrics (S3 counters of StarRocks) #> `
  -ms 1                         <# one DBMS at a time, so that they do not compete for the node #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rsr                          <# delete any existing PVC (and bucket) for the SUT before starting #> `
  -rss 50Gi                     <# size of the persistent volume claim #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class for persistent volumes #> `
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK `
  -rnw $BEXHOMA_NODES_WORKER    <# schedule frontend and workers on these nodes, one pod per node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_ssb_starrocksclusters3.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "SSB StarRocksCluster vs StarRocksClusterS3  sf=3  nw=3"


#### ClickBench Shared-Data Cluster (Example-StarRocks.md)
bexhoma clickbench `
  -dbms StarRocksCluster StarRocksClusterS3 <# shared-nothing and shared-data cluster #> `
  -xrows 10000000               <# load the first 10 million rows only #> `
  -xqr 3                        <# run each query three times in a row #> `
  -nlp 4                        <# number of data loader pods #> `
  -nw 3                         <# number of workers (backends or compute nodes) #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# hardware metrics of the SUT #> `
  -ma                           <# application metrics (S3 counters of StarRocks) #> `
  -ms 1                         <# one DBMS at a time, so that they do not compete for the node #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rsr                          <# delete any existing PVC (and bucket) for the SUT before starting #> `
  -rss 50Gi                     <# size of the persistent volume claim #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class for persistent volumes #> `
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK `
  -rnw $BEXHOMA_NODES_WORKER    <# schedule frontend and workers on these nodes, one pod per node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_clickbench_starrocksclusters3.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "ClickBench StarRocksCluster vs StarRocksClusterS3  10M rows  nw=3"


###########################################
############## Clean Folder ###############
###########################################


Write-ExperimentTotal
Invoke-CleanLogs
