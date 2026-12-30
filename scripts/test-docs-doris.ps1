#Requires -Version 5.1
# Generates documentation summaries for Doris experiments.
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


# Main example: TPC-H on Doris, quick, without monitoring
bexhoma tpch `
  -dbms Doris                   <# DBMS under test #> `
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
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_doris.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H Doris  sf=1"



####################################################
#### Monitoring ###################################
####################################################


# Monitoring: TPC-H on Doris at SF 10 with application metrics, at least 1 minute of benchmarking
bexhoma tpch `
  -dbms Doris                   <# DBMS under test #> `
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
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_doris_monitoring.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H Doris monitoring  sf=10"



####################################################
#### Persistent Storage ###########################
####################################################


# Persistent storage: TPC-H on Doris, the second run finds the data on the volume
bexhoma tpch `
  -dbms Doris                   <# DBMS under test #> `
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
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_doris_storage.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H Doris  sf=10  nc=2"



####################################################
#### Variants #####################################
####################################################


# Variant key model: TPC-H on Duplicate Key and on Unique Key tables, with a refresh stream (RF2 deletes)
bexhoma tpch `
  -dbms Doris                   <# DBMS under test #> `
  -sf 1                         <# scaling factor (controls database size in GB) #> `
  -xddl table_type=duplicate,unique  <# DDL parameter sweep: Duplicate Key and Unique Key tables #> `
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
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_doris_ddl.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H Doris table_type  sf=1  ne=3  xrs=3"



####################################################
#### TPC-DS #######################################
####################################################


# TPC-DS on Doris
bexhoma tpcds `
  -dbms Doris                   <# DBMS under test #> `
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
  run 2>&1 | Out-File "$LOG_DIR\docs_tpcds_doris.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-DS Doris  sf=3"



####################################################
#### SSB ##########################################
####################################################


# SSB on Doris, star schema
bexhoma ssb `
  -dbms Doris                   <# DBMS under test #> `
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
  run 2>&1 | Out-File "$LOG_DIR\docs_ssb_doris.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "SSB Doris  sf=10"


# SSB on Doris, flat schema
bexhoma ssb `
  -dbms Doris                   <# DBMS under test #> `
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
  run 2>&1 | Out-File "$LOG_DIR\docs_ssb_doris_flat.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "SSB Doris flat  sf=10"



####################################################
#### Refresh Stream ###############################
####################################################


# TPC-H with a refresh stream on Doris: 3 query streams and one RF1/RF2 stream in parallel
bexhoma tpch `
  -dbms Doris                   <# DBMS under test #> `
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
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_doris_refresh.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H Doris refresh  sf=1  ne=3"



####################################################
#### Cluster ######################################
####################################################


# TPC-H on DorisCluster: 3 backends, the second run finds the data on the volumes
bexhoma tpch `
  -dbms DorisCluster            <# DBMS under test: one frontend and -nw backends #> `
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
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_doriscluster.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H DorisCluster  sf=10  nw=3  nc=2"


# TPC-H on DorisCluster: 1 and 3 copies of each tablet on 3 backends
bexhoma tpch `
  -dbms DorisCluster            <# DBMS under test: one frontend and -nw backends #> `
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
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_doriscluster_copies.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H DorisCluster replication_num  sf=10  nw=3"


# TPC-DS on DorisCluster: 3 backends
bexhoma tpcds `
  -dbms DorisCluster            <# DBMS under test: one frontend and -nw backends #> `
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
  run 2>&1 | Out-File "$LOG_DIR\docs_tpcds_doriscluster.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-DS DorisCluster  sf=3  nw=3"


# SSB on DorisCluster: 3 backends, star schema
bexhoma ssb `
  -dbms DorisCluster            <# DBMS under test: one frontend and -nw backends #> `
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
  run 2>&1 | Out-File "$LOG_DIR\docs_ssb_doriscluster.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "SSB DorisCluster  sf=10  nw=3"



####################################################
#### Comparison with StarRocks ####################
####################################################


# TPC-H on StarRocks and Doris, single node, the same resources, one DBMS at a time
bexhoma tpch `
  -dbms StarRocks Doris         <# DBMS under test #> `
  -sf 10                        <# scaling factor (controls database size in GB) #> `
  -nc 2                         <# number of repeated runs per configuration (2nd run: data survives the SUT restart) #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 8                        <# number of data loader pods #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# collect SUT resource metrics #> `
  -ma                           <# collect application-level metrics #> `
  -ms 1                         <# one DBMS at a time, so that they do not compete for the nodes #> `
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
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_doris_starrocks.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H StarRocks Doris  sf=10  nc=2"


# TPC-DS on StarRocks and Doris, single node, the same resources, one DBMS at a time
bexhoma tpcds `
  -dbms StarRocks Doris         <# DBMS under test #> `
  -sf 10                        <# scaling factor (controls database size in GB) #> `
  -nc 2                         <# number of repeated runs per configuration (2nd run: data survives the SUT restart) #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 8                        <# number of data loader pods #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# collect SUT resource metrics #> `
  -ma                           <# collect application-level metrics #> `
  -ms 1                         <# one DBMS at a time, so that they do not compete for the nodes #> `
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
  run 2>&1 | Out-File "$LOG_DIR\docs_tpcds_doris_starrocks.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-DS StarRocks Doris  sf=10  nc=2"


# SSB on StarRocks and Doris, single node, the same resources, one DBMS at a time
bexhoma ssb `
  -dbms StarRocks Doris         <# DBMS under test #> `
  -sf 10                        <# scaling factor (controls database size in GB) #> `
  -nc 2                         <# number of repeated runs per configuration (2nd run: data survives the SUT restart) #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 8                        <# number of data loader pods #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# collect SUT resource metrics #> `
  -ma                           <# collect application-level metrics #> `
  -ms 1                         <# one DBMS at a time, so that they do not compete for the nodes #> `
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
  run 2>&1 | Out-File "$LOG_DIR\docs_ssb_doris_starrocks.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "SSB StarRocks Doris  sf=10  nc=2"


# TPC-H on StarRocks and Doris, 3 backends each, the same resources, one DBMS at a time
bexhoma tpch `
  -dbms StarRocksCluster DorisCluster <# DBMS under test #> `
  -sf 10                        <# scaling factor (controls database size in GB) #> `
  -nc 2                         <# number of repeated runs per configuration (2nd run: data survives the SUT restart) #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 8                        <# number of data loader pods #> `
  -nw 3                         <# number of backends (workers) #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# collect SUT resource metrics #> `
  -ma                           <# collect application-level metrics #> `
  -ms 1                         <# one DBMS at a time, so that they do not compete for the nodes #> `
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
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_doris_starrocks_cluster.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H StarRocksCluster DorisCluster  sf=10  nc=2  nw=3"


# TPC-DS on StarRocks and Doris, 3 backends each, the same resources, one DBMS at a time
bexhoma tpcds `
  -dbms StarRocksCluster DorisCluster <# DBMS under test #> `
  -sf 10                        <# scaling factor (controls database size in GB) #> `
  -nc 2                         <# number of repeated runs per configuration (2nd run: data survives the SUT restart) #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 8                        <# number of data loader pods #> `
  -nw 3                         <# number of backends (workers) #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# collect SUT resource metrics #> `
  -ma                           <# collect application-level metrics #> `
  -ms 1                         <# one DBMS at a time, so that they do not compete for the nodes #> `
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
  run 2>&1 | Out-File "$LOG_DIR\docs_tpcds_doris_starrocks_cluster.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-DS StarRocksCluster DorisCluster  sf=10  nc=2  nw=3"


# SSB on StarRocks and Doris, 3 backends each, the same resources, one DBMS at a time
bexhoma ssb `
  -dbms StarRocksCluster DorisCluster <# DBMS under test #> `
  -sf 10                        <# scaling factor (controls database size in GB) #> `
  -nc 2                         <# number of repeated runs per configuration (2nd run: data survives the SUT restart) #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 8                        <# number of data loader pods #> `
  -nw 3                         <# number of backends (workers) #> `
  -xdt                          <# also measure data transfer volume per query #> `
  -m                            <# collect SUT resource metrics #> `
  -ma                           <# collect application-level metrics #> `
  -ms 1                         <# one DBMS at a time, so that they do not compete for the nodes #> `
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
  run 2>&1 | Out-File "$LOG_DIR\docs_ssb_doris_starrocks_cluster.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "SSB StarRocksCluster DorisCluster  sf=10  nc=2  nw=3"


# ClickBench on StarRocks and Doris, single node, the same resources, one DBMS at a time
bexhoma clickbench `
  -dbms StarRocks Doris         <# DBMS under test #> `
  -xqr 3                        <# each query runs three times in a row, as upstream #> `
  -xrows 10000000               <# load the first 10 million rows only #> `
  -nc 2                         <# number of repeated runs per configuration (2nd run: data survives the SUT restart) #> `
  -nlp 4                        <# 4 loading pods in parallel, each loads its quarter of the rows #> `
  -xbatch 10000000              <# load in commands of 10M rows, each committed on its own (the same for all DBMS) #> `
  -ms 1                         <# one DBMS at a time, so that they do not compete for the nodes #> `
  -m                            <# collect SUT resource metrics #> `
  -ma                           <# collect application-level metrics #> `
  -t 1800                       <# query timeout in seconds #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 32Gi                      <# RAM limit for the SUT container (upstream: 32 GiB) #> `
  -rc 16                        <# CPU requested for the SUT container (upstream: 16 vCPU) #> `
  -rr 32Gi                      <# RAM requested for the SUT container #> `
  -rsr                          <# delete any existing PVC for the SUT before starting #> `
  -rss 100Gi                    <# size of the persistent volume claim #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class for persistent volumes #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_clickbench_doris_starrocks.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "ClickBench StarRocks Doris  10M rows  nc=2"


# ClickBench on StarRocks and Doris, 3 backends each, the same resources, one DBMS at a time
bexhoma clickbench `
  -dbms StarRocksCluster DorisCluster <# DBMS under test #> `
  -xqr 3                        <# each query runs three times in a row, as upstream #> `
  -xrows 10000000               <# load the first 10 million rows only #> `
  -nc 2                         <# number of repeated runs per configuration (2nd run: data survives the SUT restart) #> `
  -nlp 4                        <# 4 loading pods in parallel, each loads its quarter of the rows #> `
  -nw 3                         <# number of backends (workers); each tablet has 3 copies (default of both) #> `
  -xbatch 10000000              <# load in commands of 10M rows, each committed on its own (the same for all DBMS) #> `
  -ms 1                         <# one DBMS at a time, so that they do not compete for the nodes #> `
  -m                            <# collect SUT resource metrics #> `
  -ma                           <# collect application-level metrics #> `
  -t 1800                       <# query timeout in seconds #> `
  -lc 16                        <# CPU limit for the SUT container and each backend #> `
  -lr 32Gi                      <# RAM limit for the SUT container and each backend (upstream: 32 GiB) #> `
  -rc 16                        <# CPU requested for the SUT container and each backend (upstream: 16 vCPU) #> `
  -rr 32Gi                      <# RAM requested for the SUT container and each backend #> `
  -rsr                          <# delete any existing PVC for the SUT before starting #> `
  -rss 100Gi                    <# size of the persistent volume claim of each backend #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class for persistent volumes #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  -rnw $BEXHOMA_NODES_WORKER    <# schedule frontend and backends on these nodes, one pod per node #> `
  -ks no                        <# remove the SUT at the end #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_clickbench_doris_starrocks_cluster.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "ClickBench StarRocksCluster DorisCluster  10M rows  nc=2  nw=3"



###########################################
############## Clean Folder ###############
###########################################


Write-ExperimentTotal
Invoke-CleanLogs
