#!/bin/bash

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

######################## Start timing ########################
DATEANDTIME=$(date '+%d.%m.%Y %H:%M:%S');
echo "NOW: $DATEANDTIME"
SECONDS_START_SCRIPT=$SECONDS
bexhoma_start_epoch=$(date -u +%s)

######################## Show general parameters ########################
echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
echo "BEXHOMA_DATABASE:$BEXHOMA_DATABASE"
echo "BEXHOMA_EXPERIMENT:$BEXHOMA_EXPERIMENT"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"
echo "BEXHOMA_HOST:$BEXHOMA_HOST"
echo "BEXHOMA_PORT:$BEXHOMA_PORT"
echo "SF:$SF"
echo "TPCH_REFRESH_STREAMS:$TPCH_REFRESH_STREAMS"
echo "TPCH_REFRESH_STREAM_OFFSET:$TPCH_REFRESH_STREAM_OFFSET"

######################## Compute set range ########################
FIRST_SET=$((TPCH_REFRESH_STREAM_OFFSET + 1))
LAST_SET=$((TPCH_REFRESH_STREAM_OFFSET + TPCH_REFRESH_STREAMS))
echo "Applying refresh sets $FIRST_SET to $LAST_SET"

######################## Destination of raw data ########################
if test $STORE_RAW_DATA -gt 0
then
    destination_raw=/bexhoma-data/tpch-refresh/SF$SF
else
    destination_raw=/tmp/tpch-refresh/SF$SF
fi
echo "destination_raw:$destination_raw"
cd $destination_raw

######################## Show refresh files ########################
echo "Found these refresh files:"
ls $destination_raw -lh

######################## Trino client ########################
# Runs the statement in $1 with Trino's REST protocol: a POST, then a GET per nextUri until there is
# none. Rows go to /tmp/rows (one JSON array per line), the number of written rows to UPDATE_COUNT.
# Only the GETs are retried: a repeated POST could insert the rows twice.
trino() {
    UPDATE_COUNT=""
    : > /tmp/rows
    printf '%s' "$1" > /tmp/statement.sql
    if ! curl -sS --fail-with-body -X POST -H "X-Trino-User: $BEXHOMA_USER" -H "X-Trino-Source: bexhoma-refresh" \
        --data-binary @/tmp/statement.sql "http://$BEXHOMA_HOST:$BEXHOMA_PORT/v1/statement" > /tmp/answer.json
    then
        echo "Trino does not take the statement: $(head -c 1000 /tmp/answer.json)"
        return 1
    fi
    while : ; do
        if ! jq -c '.data[]?' /tmp/answer.json >> /tmp/rows
        then
            echo "Answer is no JSON: $(head -c 1000 /tmp/answer.json)"
            return 1
        fi
        ERROR=$(jq -r 'select(.error) | "\(.error.errorName): \(.error.message)"' /tmp/answer.json)
        if [ -n "$ERROR" ]
        then
            echo "$ERROR"
            return 1
        fi
        COUNT=$(jq -r '.updateCount // empty' /tmp/answer.json)
        UPDATE_COUNT="${COUNT:-$UPDATE_COUNT}"
        NEXT=$(jq -r '.nextUri // empty' /tmp/answer.json)
        [ -z "$NEXT" ] && return 0
        if ! curl -sS --fail-with-body --retry 10 --retry-connrefused -H "X-Trino-User: $BEXHOMA_USER" "$NEXT" > /tmp/answer.json
        then
            echo "Trino does not answer: $(head -c 1000 /tmp/answer.json)"
            return 1
        fi
    done
}

######################## Rows as SQL ########################
# Trino takes no files: RF1 sends INSERT ... VALUES in chunks. One letter per column of the file:
# n number, s string (quotes doubled), d date
TYPES_orders=nnsndssns
TYPES_lineitem=nnnnnnnnssdddsss
# rows per INSERT: a statement may have 1000000 characters (query.max-length)
ROWS_PER_INSERT=2000
# order keys per DELETE
KEYS_PER_DELETE=10000
values() {
    awk -F'|' -v types="$1" -v q="'" '{
        row = ""
        for (i = 1; i <= length(types); i++) {
            type = substr(types, i, 1)
            value = $i
            if (type != "n") { gsub(q, q q, value); value = q value q }
            if (type == "d") value = "DATE " value
            row = row (i > 1 ? "," : "") value
        }
        printf "%s(%s)", (NR > 1 ? "," : ""), row
    }' "$2"
}
SCHEMA="$TRINO_TARGET_CATALOG.$BEXHOMA_DATABASE"
FAILED=""

######################## Wait until all pods of job are ready ########################
echo "Decrementing job counter bexhoma-benchmarker-podcount-job-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT"
bexhoma_wait_for_pods "bexhoma-benchmarker-podcount-job-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT" "job"

######################## Wait until all pods of round are ready ########################
echo "Decrementing round counter bexhoma-benchmarker-podcount-round-$BEXHOMA_EXPERIMENT_RUN-$BEXHOMA_CLIENT-$BEXHOMA_CONFIGURATION-$BEXHOMA_EXPERIMENT"
bexhoma_wait_for_pods "bexhoma-benchmarker-podcount-round-$BEXHOMA_EXPERIMENT_RUN-$BEXHOMA_CLIENT-$BEXHOMA_CONFIGURATION-$BEXHOMA_EXPERIMENT" "round"

######################## Start measurement of time ########################
bexhoma_start_epoch=$(date -u +%s)
SECONDS_START=$SECONDS
echo "Start $SECONDS_START seconds"

######################## Apply RF1 and RF2 for each refresh set ########################
for K in $(seq $FIRST_SET $LAST_SET); do
    echo "============================"
    echo "Applying refresh set $K"

    #### RF1: insert new orders and lineitems ####
    # every chunk is a commit of its own
    for TABLE in orders lineitem; do
        FILE=$destination_raw/$TABLE.tbl.u$K
        LINES=$(wc -l < $FILE)
        echo "RF1: inserting $TABLE.tbl.u$K ($LINES rows in the file)"
        types_var="TYPES_$TABLE"
        INSERTED=0
        split -l $ROWS_PER_INSERT $FILE /tmp/rf1.$K.
        for CHUNK in /tmp/rf1.$K.*; do
            if trino "INSERT INTO $SCHEMA.$TABLE VALUES $(values "${!types_var}" $CHUNK)"
            then
                INSERTED=$((INSERTED + UPDATE_COUNT))
            fi
            rm -f $CHUNK
        done
        if [ "$INSERTED" = "$LINES" ]
        then
            echo "RF1 ok at $TABLE of set $K ($INSERTED rows)"
            echo "BEXHOMA_INGEST:rf1-$TABLE-$K:$LINES:$INSERTED:ok"
        else
            echo "RF1 failed at $TABLE of set $K ($INSERTED of $LINES rows)"
            echo "BEXHOMA_INGEST:rf1-$TABLE-$K:$LINES:$INSERTED:failed"
            FAILED="$FAILED RF1:$TABLE:$K"
        fi
    done

    #### RF2: delete orders identified in delete file, lineitem first ####
    KEYS_IN_FILE=$(wc -l < $destination_raw/delete.$K)
    echo "RF2: deleting rows from delete.$K ($KEYS_IN_FILE order keys in the file)"
    RF2_RESULT=ok
    split -l $KEYS_PER_DELETE $destination_raw/delete.$K /tmp/keys.$K.
    for CHUNK in /tmp/keys.$K.*; do
        KEYS=$(cut -d'|' -f1 $CHUNK | paste -sd, -)
        for DELETE in lineitem:l_orderkey orders:o_orderkey; do
            TABLE=${DELETE%:*}
            if trino "DELETE FROM $SCHEMA.$TABLE WHERE ${DELETE#*:} IN ($KEYS)"
            then
                echo "RF2 ok at $TABLE of set $K ($UPDATE_COUNT rows)"
            else
                echo "RF2 failed at $TABLE of set $K ($CHUNK)"
                FAILED="$FAILED RF2:$TABLE:$K"
                RF2_RESULT=failed
            fi
        done
        rm -f $CHUNK
    done
    echo "BEXHOMA_INGEST:rf2-$K:::$RF2_RESULT"

    echo "Refresh set $K done"
done

######################## End measurement of time ########################
bexhoma_end_epoch=$(date -u +%s)
SECONDS_END_SCRIPT=$SECONDS
DURATION_SCRIPT=$((SECONDS_END_SCRIPT-SECONDS_START_SCRIPT))

echo "Refresh stream done"
DATEANDTIME=$(date '+%d.%m.%Y %H:%M:%S');
echo "NOW: $DATEANDTIME"
echo "Duration $DURATION_SCRIPT seconds (script total)"
echo "BEXHOMA_DURATION:$DURATION_SCRIPT"
echo "BEXHOMA_START:$bexhoma_start_epoch"
echo "BEXHOMA_END:$bexhoma_end_epoch"

######################## Parameters summary ########################
echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
echo "BEXHOMA_DATABASE:$BEXHOMA_DATABASE"
echo "BEXHOMA_EXPERIMENT:$BEXHOMA_EXPERIMENT"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"
echo "BEXHOMA_HOST:$BEXHOMA_HOST"
echo "BEXHOMA_PORT:$BEXHOMA_PORT"
echo "SF:$SF"
echo "TPCH_REFRESH_STREAMS:$TPCH_REFRESH_STREAMS"
echo "TPCH_REFRESH_STREAM_OFFSET:$TPCH_REFRESH_STREAM_OFFSET"
echo "destination_raw:$destination_raw"

######################## Exit ########################
# no retry on failure: a repeated RF1 would insert the rows twice
if test -n "$FAILED"
then
    echo "Refresh stream failed:$FAILED"
    exit 1
fi
exit 0
