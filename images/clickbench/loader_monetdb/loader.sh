#!/bin/bash
# Loader of ClickBench into MonetDB: mclient COPY <n> RECORDS INTO hits FROM STDIN
# USING DELIMITERS '\t' of the unpacked hits.tsv (delimiters as upstream).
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
echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
echo "BEXHOMA_DATABASE:$BEXHOMA_DATABASE"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "CLICKBENCH_ROWS:$CLICKBENCH_ROWS"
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
# mclient reads the credentials from a .monetdb file; without it, it prompts
printf 'user=%s\npassword=%s\n' "$BEXHOMA_USER" "$BEXHOMA_PASSWORD" > /tmp/clickbench/.monetdb
export DOTMONETDBFILE=/tmp/clickbench/.monetdb
COMMAND="COPY $lines RECORDS INTO hits FROM STDIN USING DELIMITERS '\t'"
echo "============================"
echo "$COMMAND (part $BEXHOMA_CHILD of $BEXHOMA_NUM_PODS of $source_file)"
time clickbench_part | mclient --host $BEXHOMA_HOST --database $BEXHOMA_DATABASE --port $BEXHOMA_PORT -E UTF-8 -s "$COMMAND" - &> /tmp/OUTPUT.txt
cat /tmp/OUTPUT.txt
# any other answer than "<lines> affected rows" fails the pod
if grep -q "^$lines affected row" /tmp/OUTPUT.txt
then
    echo "Import ok"
    echo "BEXHOMA_INGEST:$part_name:$lines:$lines:ok"
else
    echo "Import failed (expected $lines affected rows)"
    echo "BEXHOMA_INGEST:$part_name:$lines:$(grep -oE '[0-9]+ affected rows?' /tmp/OUTPUT.txt | head -1 | cut -d' ' -f1):failed"
    FAILED=1
fi

######################## End ###################
clickbench_finish $FAILED
