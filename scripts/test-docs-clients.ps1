#Requires -Version 5.1
# Generates documentation summaries for the resources of the clients
# (data generator, loader, benchmarker) of every benchmark.
#
# The clients must have the nodes to themselves, so this script first waits
# until no bexhoma experiment has pods in the cluster (Wait-ClusterIdle).
# Start it last: when the other test-docs-* scripts run in parallel, queue it
# at the end of one of them; it starts once all of them are done.
# The experiments run one after another.
#
# Author: Patrick K. Erdelt
# Copyright (C) 2020 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.

. .\scripts\testfunctions.ps1

Wait-ClusterIdle


###########################################
#### TPC-H
###########################################


#### TPC-H client resources (Example-Clients.md)
bexhoma tpch `
  -dbms MonetDB                 <# DBMS under test #> `
  -sf 100                       <# scaling factor (controls database size in GB) #> `
  -nc 1                         <# number of repeated runs per configuration #> `
  -ne "1,2"                     <# parallel client counts to sweep (comma-separated) #> `
  -nlp 8                        <# number of data loader pods #> `
  -nlt 8                        <# threads per loader pod #> `
  -xii                          <# create indexes after data load #> `
  -xic                          <# enforce constraints after data load #> `
  -xis                          <# run ANALYZE after data load #> `
  -xrd                          <# generate the raw data again, so the data generator is measured #> `
  -m                            <# collect SUT resource metrics #> `
  -mc                           <# collect metrics of loader, data generator and benchmarker #> `
  -ms 1                         <# one SUT in the whole cluster at a time, so no other SUT disturbs the measurement #> `
  -t 3600                       <# query timeout in seconds #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 256Gi                     <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 256Gi                     <# RAM requested for the SUT container #> `
  -rsr                          <# delete and recreate the PVC at experiment start #> `
  -rss 1000Gi                   <# size of the persistent volume claim #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class for persistent volumes #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_tpch_monetdb_clients.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-H MonetDB clients  sf=100  ne=1,2"


###########################################
#### TPC-DS
###########################################


#### TPC-DS client resources (Example-Clients.md)
bexhoma tpcds `
  -dbms MonetDB                 <# DBMS under test #> `
  -sf 30                        <# scaling factor (controls database size in GB) #> `
  -nc 1                         <# number of repeated runs per configuration #> `
  -ne "1,2"                     <# parallel client counts to sweep (comma-separated) #> `
  -nlp 8                        <# number of data loader pods #> `
  -nlt 8                        <# threads per loader pod #> `
  -xii                          <# create indexes after data load #> `
  -xic                          <# enforce constraints after data load #> `
  -xis                          <# run ANALYZE after data load #> `
  -xrd                          <# generate the raw data again, so the data generator is measured #> `
  -m                            <# collect SUT resource metrics #> `
  -mc                           <# collect metrics of loader, data generator and benchmarker #> `
  -ms 1                         <# one SUT in the whole cluster at a time, so no other SUT disturbs the measurement #> `
  -t 14400                      <# query timeout in seconds #> `
  -lr 1024Gi                    <# RAM limit for the SUT container #> `
  -rr 900Gi                     <# RAM requested for the SUT container #> `
  -rsr                          <# delete and recreate the PVC at experiment start #> `
  -rss 3000Gi                   <# size of the persistent volume claim #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class for persistent volumes #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_tpcds_monetdb_clients.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "TPC-DS MonetDB clients  sf=30  ne=1,2"


###########################################
#### SSB
###########################################


#### SSB client resources (Example-Clients.md)
bexhoma ssb `
  -dbms MonetDB                 <# DBMS under test #> `
  -sf 100                       <# scaling factor (lineorder has about 6 million rows per SF) #> `
  -nc 1                         <# number of repeated runs per configuration #> `
  -ne "1,2"                     <# parallel client counts to sweep (comma-separated) #> `
  -nlp 8                        <# number of data loader pods #> `
  -nlt 8                        <# threads per loader pod #> `
  -xii                          <# create indexes after data load #> `
  -xic                          <# add primary and foreign keys after data load #> `
  -xis                          <# run statistics after data load #> `
  -xrd                          <# generate the raw data again, so the data generator is measured #> `
  -m                            <# collect SUT resource metrics #> `
  -mc                           <# collect metrics of loader, data generator and benchmarker #> `
  -ms 1                         <# one SUT in the whole cluster at a time, so no other SUT disturbs the measurement #> `
  -t 3600                       <# query timeout in seconds #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 256Gi                     <# RAM limit for the SUT container #> `
  -rc 16                        <# CPU requested for the SUT container #> `
  -rr 256Gi                     <# RAM requested for the SUT container #> `
  -rsr                          <# delete and recreate the PVC at experiment start #> `
  -rss 1000Gi                   <# size of the persistent volume claim #> `
  -rst $BEXHOMA_STORAGE_CLASS   <# storage class for persistent volumes #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_ssb_monetdb_clients.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "SSB MonetDB clients  sf=100  ne=1,2"


###########################################
#### ClickBench
###########################################


#### ClickBench client resources (Example-Clients.md)
bexhoma clickbench `
  -dbms ClickHouse              <# DBMS under test #> `
  -xqr 3                        <# each query runs three times (as upstream) #> `
  -ne "1,2"                     <# parallel client counts to sweep (comma-separated) #> `
  -nlp 4                        <# 4 loading pods in parallel, each loads its quarter of the rows #> `
  -xbatch 10000000              <# load in commands of 10M rows, each committed on its own (the same for all DBMS) #> `
  -xrd                          <# download the data set again, so the data generator is measured #> `
  -m                            <# collect SUT resource metrics #> `
  -mc                           <# collect metrics of loader, data generator and benchmarker #> `
  -ms 1                         <# one SUT in the whole cluster at a time, so no other SUT disturbs the measurement #> `
  -t 1800                       <# query timeout in seconds #> `
  -lc 16                        <# CPU limit for the SUT container #> `
  -lr 32Gi                      <# RAM limit for the SUT container (upstream: 32 GiB) #> `
  -rc 16                        <# CPU requested for the SUT container (upstream: 16 vCPU) #> `
  -rr 32Gi                      <# RAM requested for the SUT container #> `
  -rsr                          <# delete and recreate the PVC at experiment start, so the data is loaded #> `
  -rss 100Gi                    <# size of the persistent volume claim #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_clickbench_clickhouse_clients.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "ClickBench ClickHouse clients  ne=1,2"


###########################################
#### YCSB
###########################################


#### YCSB client resources (Example-Clients.md)
bexhoma ycsb `
  -dbms PostgreSQL              <# DBMS under test #> `
  -sf 10                        <# scaling factor (number of records in millions) #> `
  -xwl a                        <# YCSB workload template (a = 50% read / 50% update) #> `
  -xtb 16384                    <# base ops/s used to compute throughput targets (2^14) #> `
  -xnbf 4                       <# throughput target as a multiple of the base ops/s #> `
  -xnlf 4                       <# loading throughput target as a multiple of the base ops/s #> `
  -nc 1                         <# number of repeated runs per configuration #> `
  -ne 1                         <# parallel client counts to sweep (comma-separated) #> `
  -nlp 8                        <# number of data loader pods #> `
  -nlt 64                       <# threads per loader pod #> `
  -nbp "1,8"                    <# benchmarking pod counts to sweep (comma-separated) #> `
  -nbt 64                       <# threads per benchmarking pod #> `
  -m                            <# collect SUT resource metrics #> `
  -mc                           <# collect metrics of loader and benchmarker #> `
  -ms $BEXHOMA_MS               <# max simultaneous DBMS configurations #> `
  -rsr                          <# delete and recreate the PVC at experiment start, so the loader is measured #> `
  -rss 50Gi                     <# size of the persistent volume claim #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_ycsb_postgresql_clients.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "YCSB clients  sf=10  nbp=1,8"


###########################################
#### Benchbase
###########################################


#### Benchbase client resources (Example-Clients.md)
bexhoma benchbase `
  -dbms PostgreSQL              <# DBMS under test #> `
  -sf 16                        <# scaling factor (controls database size) #> `
  -xsd 5                        <# benchmark duration in minutes #> `
  -xtb 0                        <# no throughput target, every terminal runs as fast as it can #> `
  -nbp 1                        <# one benchmarking pod #> `
  -nbt "40,80,160,320"          <# terminals to sweep (comma-separated) #> `
  -m                            <# collect SUT resource metrics #> `
  -mc                           <# collect metrics of loader and benchmarker #> `
  -ms $BEXHOMA_MS               <# max simultaneous DBMS configurations #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rsr                          <# delete and recreate the PVC at experiment start, so the loader is measured #> `
  -rss 50Gi                     <# size of the persistent volume claim #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_benchbase_postgresql_clients.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "Benchbase clients  sf=16  nbt=40,80,160,320"


###########################################
#### HammerDB
###########################################


#### HammerDB client resources (Example-Clients.md)
bexhoma hammerdb `
  -dbms PostgreSQL              <# DBMS under test #> `
  -sf 48                        <# scaling factor (number of warehouses) #> `
  -xsd 5                        <# benchmark duration in minutes #> `
  -nlt 16                       <# threads per loader pod (virtual users building the schema) #> `
  -nbp 1                        <# one benchmarking pod #> `
  -nbt "8,16,32,64"             <# virtual users to sweep (comma-separated) #> `
  -m                            <# collect SUT resource metrics #> `
  -mc                           <# collect metrics of loader and benchmarker #> `
  -ms $BEXHOMA_MS               <# max simultaneous DBMS configurations #> `
  -lr 64Gi                      <# RAM limit for the SUT container #> `
  -rr 64Gi                      <# RAM requested for the SUT container #> `
  -rsr                          <# delete and recreate the PVC at experiment start, so the loader is measured #> `
  -rss 50Gi                     <# size of the persistent volume claim #> `
  -rnn $BEXHOMA_NODE_SUT        <# schedule SUT pod on this node #> `
  -rnl $BEXHOMA_NODE_LOAD       <# schedule loader pods on this node #> `
  -rnb $BEXHOMA_NODE_BENCHMARK  <# schedule benchmarker pods on this node #> `
  run 2>&1 | Out-File "$LOG_DIR\docs_hammerdb_postgresql_clients.log" -Encoding utf8

Write-ExperimentResult $LASTEXITCODE "HammerDB clients  sf=48  nbt=8,16,32,64"


###########################################
############## Clean Folder ###############
###########################################


Write-ExperimentTotal
Invoke-CleanLogs
