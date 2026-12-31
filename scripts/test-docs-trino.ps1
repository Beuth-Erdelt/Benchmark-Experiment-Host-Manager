#Requires -Version 5.1
# Generates documentation summaries for Trino experiments.
#
# Runs a parameterised sequence of bexhoma experiments, waits for each to
# complete, writes logs, and extracts summaries into separate files.
# Trino keeps its tables in object storage: the cluster context needs an entry
# in object_stores, see docs/Storage.md.
#
# Author: Patrick K. Erdelt
# Copyright (C) 2026 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.

. .\scripts\testfunctions.ps1



####################################################
#### Main Example ##################################
####################################################


# Main example: TPC-H on Trino, quick, without monitoring
bexhoma tpch `
  -dbms Trino                   <# DBMS under test #> `
  -sf 1                         <# scaling factor (controls database size in GB) #> `
  -nc 1                         <# number of repeated runs per configuration #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 1                        <# one loader pod: it sends the statements, Trino generates the data #> `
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
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_trino.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H Trino  sf=1"



####################################################
#### Monitoring ####################################
####################################################


# Monitoring: TPC-H on Trino at SF 10 with application metrics, at least 1 minute of benchmarking
bexhoma tpch `
  -dbms Trino                   <# DBMS under test #> `
  -sf 10                        <# scaling factor (controls database size in GB) #> `
  -xqr 10                       <# repeat each query 10 times, so the benchmarking phase lasts long enough for monitoring #> `
  -nc 1                         <# number of repeated runs per configuration #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 1                        <# one loader pod: it sends the statements, Trino generates the data #> `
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
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_trino_monitoring.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H Trino monitoring  sf=10"



####################################################
#### Persistent Storage ############################
####################################################


# Persistent storage: TPC-H on Trino, the second run finds catalog and bucket
bexhoma tpch `
  -dbms Trino                   <# DBMS under test #> `
  -sf 10                        <# scaling factor (controls database size in GB) #> `
  -nc 2                         <# number of repeated runs per configuration (2nd run: data survives the SUT restart) #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 1                        <# one loader pod: it sends the statements, Trino generates the data #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# collect SUT resource metrics #> `
  -ma                           <# collect application-level metrics #> `
  -ms $BEXHOMA_MS               <# max simultaneous DBMS configurations #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rsr                          <# delete any existing PVC (and bucket) for the SUT before starting #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class of the volume of the catalog #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_trino_storage.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H Trino storage  sf=10  nc=2"



####################################################
#### Cache #########################################
####################################################


# Cache: TPC-H on Trino with a cache of the tables on the volume
bexhoma tpch `
  -dbms Trino                   <# DBMS under test #> `
  -sf 10                        <# scaling factor (controls database size in GB) #> `
  -xqr 2                        <# run each query twice in a row #> `
  -nc 2                         <# number of repeated runs per configuration (2nd run: data survives the SUT restart) #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 1                        <# one loader pod: it sends the statements, Trino generates the data #> `
  --set 'deployment[bexhoma-deployment-trino].container[dbms].env.BEXHOMA_S3_CACHE_SIZE=20Gi' <# size of the cache of the tables #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# collect SUT resource metrics #> `
  -ma                           <# collect application-level metrics #> `
  -ms $BEXHOMA_MS               <# max simultaneous DBMS configurations #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rsr                          <# delete any existing PVC (and bucket) for the SUT before starting #> `
  -rss 30Gi                     <# size of the volume of catalog and cache #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class of the volume of catalog and cache #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_trino_cache.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H Trino with cache  sf=10  nc=2"



####################################################
#### Partitions ####################################
####################################################


# Variant partitions: TPC-H on Trino without and with partitions by year
bexhoma tpch `
  -dbms Trino                   <# DBMS under test #> `
  -sf 10                        <# scaling factor (controls database size in GB) #> `
  -xddl partition_orders=none,year <# DDL parameter sweep: the table without and with partitions by year #> `
  -xddl partition_lineitem=none,year <# DDL parameter sweep: the table without and with partitions by year #> `
  -nc 1                         <# number of repeated runs per configuration #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 1                        <# one loader pod: it sends the statements, Trino generates the data #> `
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
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_trino_ddl.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H Trino partitions  sf=10"



####################################################
#### Refresh Stream ################################
####################################################


# Refresh stream: TPC-H on Trino with 3 query streams and a refresh stream
bexhoma tpch `
  -dbms Trino                   <# DBMS under test #> `
  -sf 1                         <# scaling factor (controls database size in GB) #> `
  -ne 3                         <# parallel query streams #> `
  -xrs 3                        <# refresh stream: apply 3 RF1+RF2 pairs per benchmarking round, in parallel with the query streams #> `
  -nlp 1                        <# one loader pod: it sends the statements, Trino generates the data #> `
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
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_trino_refresh.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H Trino refresh  sf=1  ne=3  xrs=3"



####################################################
#### TPC-DS ########################################
####################################################


# TPC-DS on Trino
bexhoma tpcds `
  -dbms Trino                   <# DBMS under test #> `
  -sf 3                         <# scaling factor (controls database size in GB) #> `
  -nc 1                         <# number of repeated runs per configuration #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 1                        <# one loader pod: it sends the statements, Trino generates the data #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# collect SUT resource metrics #> `
  -ma                           <# collect application-level metrics #> `
  -ms $BEXHOMA_MS               <# max simultaneous DBMS configurations #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rsr                          <# delete any existing PVC (and bucket) for the SUT before starting #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class of the volume of the catalog #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_tpcds_trino.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-DS Trino  sf=3"



####################################################
#### Cluster #######################################
####################################################


# TPC-H on Trino with 3 workers, the second run finds catalog and bucket
bexhoma tpch `
  -dbms Trino                   <# DBMS under test #> `
  -sf 10                        <# scaling factor (controls database size in GB) #> `
  -nc 2                         <# number of repeated runs per configuration (2nd run: data survives the SUT restart) #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 1                        <# one loader pod: it sends the statements, Trino generates the data #> `
  -nw 3                         <# number of workers #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# collect SUT resource metrics #> `
  -ma                           <# collect application-level metrics #> `
  -ms $BEXHOMA_MS               <# max simultaneous DBMS configurations #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rsr                          <# delete any existing PVC (and bucket) for the SUT before starting #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class of the volume of the catalog #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  -rnw $BEXHOMA_NODES_WORKER    <# schedule the workers on these nodes, one pod per node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_trino_cluster.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H Trino  sf=10  nw=3  nc=2"



####################################################
#### Cluster TPC-DS ################################
####################################################


# TPC-DS on Trino with 3 workers
bexhoma tpcds `
  -dbms Trino                   <# DBMS under test #> `
  -sf 10                        <# scaling factor (controls database size in GB) #> `
  -nc 1                         <# number of repeated runs per configuration #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 1                        <# one loader pod: it sends the statements, Trino generates the data #> `
  -nw 3                         <# number of workers #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# collect SUT resource metrics #> `
  -ma                           <# collect application-level metrics #> `
  -ms $BEXHOMA_MS               <# max simultaneous DBMS configurations #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rsr                          <# delete any existing PVC (and bucket) for the SUT before starting #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class of the volume of the catalog #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  -rnw $BEXHOMA_NODES_WORKER    <# schedule the workers on these nodes, one pod per node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_tpcds_trino_cluster.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-DS Trino  sf=10  nw=3"


###########################################
############## Clean Folder ###############
###########################################


Write-ExperimentTotal
Invoke-CleanLogs
