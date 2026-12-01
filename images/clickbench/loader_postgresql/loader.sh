#!/bin/bash
# Loader of ClickBench into PostgreSQL (and PostgreSQL compatible DBMS): psql \copy
# FROM STDIN of the unpacked hits.tsv (text format, as upstream). With several pods,
# each loads its part of the lines (split -n l/<child>/<pods>). With one pod and
# CLICKBENCH_COPY_FREEZE=1, the table is truncated and loaded with FREEZE in one
# transaction, as upstream. CLICKBENCH_BATCH=N > 0 loads one \copy per N lines, each
# committed on its own (no FREEZE), the same in all ClickBench loaders.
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
echo "BEXHOMA_SCHEMA:$BEXHOMA_SCHEMA"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "CLICKBENCH_ROWS:$CLICKBENCH_ROWS"
echo "CLICKBENCH_COPY_FREEZE:$CLICKBENCH_COPY_FREEZE"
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
# with one pod, no batches and CLICKBENCH_COPY_FREEZE=1: TRUNCATE + COPY FREEZE in one transaction, as upstream
if test "${CLICKBENCH_BATCH:-0}" -le 0 && test $BEXHOMA_NUM_PODS -eq 1 && test "${CLICKBENCH_COPY_FREEZE:-1}" -gt 0
then
    printf 'BEGIN;\nTRUNCATE TABLE hits;\n\copy hits FROM pstdin WITH (FREEZE)\nCOMMIT;\n' > /tmp/load.sql
else
    printf '\copy hits FROM pstdin\n' > /tmp/load.sql
fi
export PGOPTIONS="--search_path=$BEXHOMA_SCHEMA"
clickbench_load_part() {
    psql -v ON_ERROR_STOP=1 -U $BEXHOMA_USER -d $BEXHOMA_DATABASE -h $BEXHOMA_HOST -p $BEXHOMA_PORT -f /tmp/load.sql
}
echo "============================"
cat /tmp/load.sql
echo "($lines lines of $source_file, part $BEXHOMA_CHILD of $BEXHOMA_NUM_PODS)"
time clickbench_load clickbench_load_part
EXITCODE=$?
cat /tmp/OUTPUT.txt
# psql answers "COPY <rows>" per load; an error or fewer rows in total fails the pod
FAILED=0
copied=$(grep -oxE 'COPY [0-9]+' /tmp/OUTPUT.txt | awk '{ s += $2 } END { print s + 0 }')
if test $EXITCODE -eq 0 && test "$copied" -eq "$lines"
then
    echo "Import ok"
    echo "BEXHOMA_INGEST:$part_name:$lines:$lines:ok"
else
    echo "Import failed (expected $lines rows, COPY reported $copied)"
    echo "BEXHOMA_INGEST:$part_name:$lines:$copied:failed"
    FAILED=1
fi

######################## End ###################
clickbench_finish $FAILED
