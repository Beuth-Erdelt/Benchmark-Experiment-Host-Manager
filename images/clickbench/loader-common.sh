#!/bin/bash
# Shared part of the ClickBench loaders, copied into every loader image (the build
# context of the loaders is images/clickbench, so they can share this file; the
# loaders only differ in the client that sends the data).
# Sourced by loader.sh after BEXHOMA_CHILD is known.
#
# Authors: Patrick K. Erdelt
# Copyright (C) 2026 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.

clickbench_source() {
    # sets source_file, part_name and lines (rows of this pod's part)
    if test $STORE_RAW_DATA -gt 0
    then
        base_raw=/data/clickbench/tsv
    else
        base_raw=/tmp/clickbench/tsv
    fi
    if test "${CLICKBENCH_ROWS:-0}" -gt 0
    then
        rows_folder=$base_raw/rows-$CLICKBENCH_ROWS
    else
        rows_folder=$base_raw/all
    fi
    source_file=$rows_folder/hits.tsv
    echo "source_file:$source_file"
    if [ ! -f "$rows_folder/.complete" ]; then
        echo "FATAL: $rows_folder/.complete missing; the generator did not provide the data"
        exit 1
    fi
    ls -l $rows_folder
    if test $BEXHOMA_NUM_PODS -gt 1
    then
        part_name=hits.tsv.$BEXHOMA_CHILD
        # counted before the time measurement, so the load time is the load only
        lines=$(clickbench_part | wc -l)
    else
        part_name=hits.tsv
        lines=$(cat $rows_folder/hits.tsv.rows)
    fi
    echo "Rows of this pod's part ($part_name): $lines"
}

clickbench_part() {
    # this pod's lines of the source file, to stdout
    if test $BEXHOMA_NUM_PODS -gt 1
    then
        split -n l/$BEXHOMA_CHILD/$BEXHOMA_NUM_PODS $source_file
    else
        cat $source_file
    fi
}

clickbench_wait_counter() {
    # clickbench_wait_counter <key> <what>
    echo "Decrementing $2 counter $1"
    redis-cli -h 'bexhoma-messagequeue' decr "$1"
    while : ; do
        PODS_MISSING="$(redis-cli -h 'bexhoma-messagequeue' get $1)"
        echo "Pods still missing in $2: $PODS_MISSING"
        if [[ "$PODS_MISSING" =~ ^-?[0-9]+$ ]] && test "$PODS_MISSING" -le 0
        then
            echo "OK, all pods in $2 are ready."
            break
        else
            sleep 1
        fi
    done
}

clickbench_barriers() {
    if test $BEXHOMA_SYNCH_LOAD -gt 0
    then
        clickbench_wait_counter "bexhoma-loader-podcount-job-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT-$BEXHOMA_DATA_JOB" job
        clickbench_wait_counter "bexhoma-loader-podcount-round-$BEXHOMA_CONFIGURATION-$BEXHOMA_EXPERIMENT" round
    fi
}

clickbench_finish() {
    # clickbench_finish <failed 0|1>: timing lines and exit
    bexhoma_end_epoch=$(date -u +%s)
    SECONDS_END=$SECONDS
    DURATION=$((SECONDS_END-SECONDS_START))
    echo "End $SECONDS_END seconds"
    echo "Duration $DURATION seconds"
    echo "Loading done"
    DATEANDTIME=$(date '+%d.%m.%Y %H:%M:%S');
    echo "NOW: $DATEANDTIME"
    DURATION_SCRIPT=$((SECONDS-SECONDS_START_SCRIPT))
    echo "Duration $DURATION_SCRIPT seconds (script total)"
    echo "BEXHOMA_DURATION:$DURATION_SCRIPT"
    echo "BEXHOMA_START:$bexhoma_start_epoch"
    echo "BEXHOMA_END:$bexhoma_end_epoch"
    echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
    echo "BEXHOMA_EXPERIMENT:$BEXHOMA_EXPERIMENT"
    echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
    echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
    echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
    echo "source_file:$source_file"
    if test $1 -ne 0; then
        echo "Failed tables: hits"
        exit 1
    fi
    exit 0
}
