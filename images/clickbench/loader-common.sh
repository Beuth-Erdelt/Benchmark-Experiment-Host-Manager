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

######################## Wait for the other pods ########################
# The same in every script (tests/test_pod_scripts.py compares the copies).
bexhoma_wait_for_pods() {
    # bexhoma_wait_for_pods <counter> <what>: check in at a Redis counter and wait until all pods did.
    # Gives up when the counter cannot be read for BEXHOMA_COUNTER_TIMEOUT seconds (Redis gone or
    # restarted): it never comes back. Waiting for slow pods has no limit here, bexhoma watches that.
    local _reply _limit="${BEXHOMA_COUNTER_TIMEOUT:-900}" _readable=$SECONDS
    while : ; do
        _reply="$(redis-cli -h 'bexhoma-messagequeue' decr "$1" 2>&1)"
        echo "$_reply"
        # only without a connection it is certain that the counter was not changed
        [[ "$_reply" == *"Could not connect"* ]] || break
        if test $((SECONDS - _readable)) -ge "$_limit"
        then
            echo "FATAL: counter $1 not reachable for $_limit seconds"
            exit 1
        fi
        sleep 1
    done
    while : ; do
        PODS_MISSING="$(redis-cli -h 'bexhoma-messagequeue' get "$1")"
        echo "Pods still missing in $2: $PODS_MISSING"
        if [[ "$PODS_MISSING" =~ ^-?[0-9]+$ ]]
        then
            _readable=$SECONDS
            if test "$PODS_MISSING" -le 0
            then
                echo "OK, all pods in $2 are ready."
                break
            fi
        elif test $((SECONDS - _readable)) -ge "$_limit"
        then
            echo "FATAL: counter $1 not readable for $_limit seconds"
            exit 1
        fi
        sleep 1
    done
}

clickbench_source() {
    # sets source_file, part_name and lines (rows of this pod's part);
    # CLICKBENCH_FORMAT=parquet: the one Parquet file instead of the TSV
    local _cb_format="${CLICKBENCH_FORMAT:-tsv}"
    local _cb_file=hits.$_cb_format
    if test $STORE_RAW_DATA -gt 0
    then
        base_raw=/bexhoma-data/clickbench/$_cb_format
    else
        base_raw=/tmp/clickbench/$_cb_format
    fi
    if test "${CLICKBENCH_ROWS:-0}" -gt 0
    then
        rows_folder=$base_raw/rows-$CLICKBENCH_ROWS
    else
        rows_folder=$base_raw/all
    fi
    source_file=$rows_folder/$_cb_file
    echo "source_file:$source_file"
    if [ ! -f "$rows_folder/.complete" ]; then
        echo "FATAL: $rows_folder/.complete missing; the generator did not provide the data"
        exit 1
    fi
    ls -l $rows_folder
    if test $BEXHOMA_NUM_PODS -gt 1
    then
        part_name=$_cb_file.$BEXHOMA_CHILD
        # counted before the time measurement, so the load time is the load only
        lines=$(clickbench_part | wc -l)
    else
        part_name=$_cb_file
        lines=$(cat $rows_folder/$_cb_file.rows)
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

clickbench_batch() {
    # clickbench_batch <function> <batch number from 0>: one call of <function> with the lines
    # of stdin, framed by timestamped lines on fd 3 (the pod log; the output of <function> goes
    # to /tmp/OUTPUT.txt), and /tmp/batch_failed on failure
    local _cb_batch=$(( $2 + 1 ))
    echo "$(date '+%d.%m.%Y %H:%M:%S') batch $_cb_batch of $BATCH_COUNT: $BATCH_LINES lines, started" >&3
    local _cb_start=$SECONDS
    "$1"
    local _cb_code=$?
    echo "$(date '+%d.%m.%Y %H:%M:%S') batch $_cb_batch of $BATCH_COUNT: exit code $_cb_code after $((SECONDS - _cb_start)) s" >&3
    test $_cb_code -eq 0 || touch /tmp/batch_failed
}

clickbench_load() {
    # clickbench_load <function>: sends this pod's lines to <function>, which reads them
    # from stdin and finds their number in $BATCH_LINES; its output goes to /tmp/OUTPUT.txt.
    # CLICKBENCH_BATCH=N > 0 calls <function> once per N lines, each load committed on its
    # own; otherwise once for all lines (one batch). Start and end of every batch are
    # printed with a timestamp. After a failed call the remaining batches are skipped.
    # Returns non-zero if a call failed.
    CLICKBENCH_BATCH="${CLICKBENCH_BATCH:-0}"
    rm -f /tmp/batch_failed
    if test "$CLICKBENCH_BATCH" -gt 0
    then
        BATCH_COUNT=$(( (lines + CLICKBENCH_BATCH - 1) / CLICKBENCH_BATCH ))
        echo "(batches of $CLICKBENCH_BATCH lines)"
        export -f "$1" clickbench_batch
        export lines CLICKBENCH_BATCH BATCH_COUNT
        # split names the batches x000000, x000001, ...; the last batch holds the rest
        clickbench_part | SHELL=/bin/bash split -d -a 6 -l "$CLICKBENCH_BATCH" --filter='test -e /tmp/batch_failed && exec cat > /dev/null; i=$((10#${FILE#x})); BATCH_LINES=$((lines - i * CLICKBENCH_BATCH)); test $BATCH_LINES -gt $CLICKBENCH_BATCH && BATCH_LINES=$CLICKBENCH_BATCH; export BATCH_LINES; clickbench_batch '"$1"' $i' 3>&1 &> /tmp/OUTPUT.txt
    else
        BATCH_COUNT=1
        BATCH_LINES=$lines
        export BATCH_LINES
        clickbench_part | clickbench_batch "$1" 0 3>&1 &> /tmp/OUTPUT.txt
    fi
    ! test -e /tmp/batch_failed
}

clickbench_wait_counter() {
    # clickbench_wait_counter <key> <what>
    echo "Decrementing $2 counter $1"
    bexhoma_wait_for_pods "$1" "$2"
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
