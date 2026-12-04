#Requires -Version 5.1
# Stream 1 of 3 of the test-docs-* scripts.
#
# The three streams run all test-docs-* scripts, one stream per PowerShell window,
# about the same total run time each (from the durations of the recorded runs).
# The scripts of a stream run one after another; a failed script does not stop the stream.
# test-docs-clients comes last but one: it waits until the other streams are done
# (Wait-ClusterIdle / wait_cluster_idle), so its clients have the nodes to themselves.
# test-docs-modes comes after it: it deletes all objects of a benchmark in the namespace
# (kubectl delete all -l app=bexhoma,usecase=...), which would break the runs of other streams.
#
# Every test-docs-* script belongs to exactly one stream (tests/test_docs_streams.py).
#
# Author: Patrick K. Erdelt
# Copyright (C) 2020 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.

$streamScripts = @(
    'test-docs-citus'
    'test-docs-benchbase-others'
    'test-docs-appmetrics'
    'test-docs-cockroachdb'
    'test-docs-hammerdb'
    'test-docs-tpcds'
    'test-docs-pgbouncer'
    'test-docs-tpch'
    'test-docs-cedardb'
    'test-docs-sqlserver'
    'test-docs-valkey'
    'test-docs-pgduckdb'
    'test-docs-aerospike'
    'test-docs-clients'
    'test-docs-modes'
)

# the test-docs-* scripts use paths relative to the repository root
Push-Location (Join-Path $PSScriptRoot '..')
try {
    foreach ($script in $streamScripts) {
        Write-Host "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'): [STREAM] starting $script"
        & ".\scripts\$script.ps1"
        Write-Host "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'): [STREAM] finished $script"
    }
} finally {
    Pop-Location
}
