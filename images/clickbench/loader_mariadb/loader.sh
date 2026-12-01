#!/bin/bash
# Loader of ClickBench into MariaDB (ColumnStore): LOAD DATA LOCAL INFILE '/dev/stdin' INTO TABLE
# hits FIELDS TERMINATED BY '\t' of the unpacked hits.tsv (backslash escapes as in TSV).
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
# the table is in the database named after the volume (clickbench)
BEXHOMA_DATABASE=$BEXHOMA_VOLUME
echo "MYSQL_CLIENT_OPTIONS:$MYSQL_CLIENT_OPTIONS"
mysql --version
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
# ROW_COUNT() is the number of rows LOAD DATA inserted; the COMMIT is needed when the
# load durability script switched autocommit off
clickbench_load_part() {
    mysql $MYSQL_CLIENT_OPTIONS --local-infile=1 --batch --skip-column-names --user=$BEXHOMA_USER --password=$BEXHOMA_PASSWORD --host $BEXHOMA_HOST --port $BEXHOMA_PORT --database $BEXHOMA_DATABASE -e "LOAD DATA LOCAL INFILE '/dev/stdin' INTO TABLE $BEXHOMA_DATABASE.hits FIELDS TERMINATED BY '\t'; SELECT ROW_COUNT(); COMMIT;"
}
echo "============================"
echo "LOAD DATA LOCAL INFILE '/dev/stdin' INTO TABLE $BEXHOMA_DATABASE.hits FIELDS TERMINATED BY '\t'; SELECT ROW_COUNT(); COMMIT; ($lines lines of $source_file, part $BEXHOMA_CHILD of $BEXHOMA_NUM_PODS)"
time clickbench_load clickbench_load_part
EXITCODE=$?
cat /tmp/OUTPUT.txt
# each load answers only its row count; an error or fewer rows in total fails the pod
copied=$(grep -xE '[0-9]+' /tmp/OUTPUT.txt | awk '{ s += $1 } END { print s + 0 }')
if test $EXITCODE -eq 0 && test "$copied" -eq "$lines"
then
    echo "Import ok"
    echo "BEXHOMA_INGEST:$part_name:$lines:$lines:ok"
else
    echo "Import failed (expected $lines rows, got $copied)"
    echo "BEXHOMA_INGEST:$part_name:$lines:$copied:failed"
    FAILED=1
fi

######################## End ###################
clickbench_finish $FAILED
