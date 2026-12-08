#!/bin/bash
# Loader of ClickBench into ClickHouse: clickhouse-client INSERT INTO hits FORMAT TSV of the
# unpacked hits.tsv (TSV as written by ClickHouse). The client prints no row count, the exit
# code is all there is.
# With several pods, each loads its part of the lines (split -n l/<child>/<pods>).
#
# Authors: Patrick K. Erdelt
# Copyright (C) 2026 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.

######################## Start timing ########################
DATEANDTIME=$(date '+%d.%m.%Y %H:%M:%S');
echo "NOW: $DATEANDTIME"
SECONDS_START_SCRIPT=$SECONDS

######################## Show general parameters ########################
echo "CLICKHOUSE_PORT:$CLICKHOUSE_PORT"
echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
echo "BEXHOMA_DATABASE:$BEXHOMA_DATABASE"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "CLICKBENCH_ROWS:$CLICKBENCH_ROWS"
echo "CLICKBENCH_BATCH:$CLICKBENCH_BATCH"
BEXHOMA_CHILD=$(cat /tmp/clickbench/BEXHOMA_CHILD )
echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
BEXHOMA_DATA_JOB="${BEXHOMA_DATA_JOB:-1}"

######################## Source file and this pod's part ########################
. /tmp/loader-common.sh
clickbench_source

######################## Wait until all pods of job and round are ready ########################
clickbench_barriers

######################## Start measurement of time ########################
bexhoma_start_epoch=$(date -u +%s)
SECONDS_START=$SECONDS
echo "Start $SECONDS_START seconds"

######################## Execute loading ###################
FAILED=0
clickbench_load_part() {
    clickhouse-client --host $BEXHOMA_HOST --port $CLICKHOUSE_PORT --database $BEXHOMA_DATABASE --query "INSERT INTO hits FORMAT TSV"
}
echo "============================"
echo "INSERT INTO hits FORMAT TSV ($lines lines of $source_file, part $BEXHOMA_CHILD of $BEXHOMA_NUM_PODS)"
time clickbench_load clickbench_load_part
EXITCODE=$?
cat /tmp/OUTPUT.txt
if test $EXITCODE -eq 0
then
    echo "Import ok"
    echo "BEXHOMA_INGEST:$part_name:$lines::ok"
else
    # no retry: a failed INSERT may have written some blocks already
    echo "Import failed"
    echo "BEXHOMA_INGEST:$part_name:$lines::failed"
    FAILED=1
fi

######################## End ###################
clickbench_finish $FAILED
