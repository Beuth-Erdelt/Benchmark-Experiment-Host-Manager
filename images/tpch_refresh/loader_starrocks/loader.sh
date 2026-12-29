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
echo "STARROCKS_HTTP_PORT:$STARROCKS_HTTP_PORT"
echo "STARROCKS_LOAD_TIMEOUT:$STARROCKS_LOAD_TIMEOUT"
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

######################## StarRocks connection ########################
# RF1: Stream Load (HTTP) per file, a single transaction each; RF2: DELETE over the MySQL protocol
# of the frontend (BEXHOMA_PORT, as JDBC). '|'-separated, trailing '|' removed by the generator
# (TRANSFORM_RAW_DATA). lineitem lists l_linenumber second (key columns first), so the file order
# of lineitem is named.
SQL="mariadb --skip-ssl --batch --host=$BEXHOMA_HOST --port=$BEXHOMA_PORT --user=$BEXHOMA_USER --database=$BEXHOMA_DATABASE"
if [ -n "$BEXHOMA_PASSWORD" ]
then
    SQL="$SQL --password=$BEXHOMA_PASSWORD"
fi
COLUMNS_lineitem="l_orderkey,l_partkey,l_suppkey,l_linenumber,l_quantity,l_extendedprice,l_discount,l_tax,l_returnflag,l_linestatus,l_shipdate,l_commitdate,l_receiptdate,l_shipinstruct,l_shipmode,l_comment"
# order keys per DELETE statement: StarRocks refuses more than max_allowed_in_element_num_of_delete
# (default 10000) values in an IN list of a DELETE
KEYS_PER_DELETE=10000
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
    for TABLE in orders lineitem; do
        FILE=$destination_raw/$TABLE.tbl.u$K
        LINES=$(wc -l < $FILE)
        echo "RF1: Stream Load $TABLE.tbl.u$K ($LINES rows in the file)"
        columns_var="COLUMNS_$TABLE"
        HEADER_COLUMNS=()
        if [ -n "${!columns_var}" ]
        then
            HEADER_COLUMNS=(-H "columns:${!columns_var}")
        fi
        curl --location-trusted -sS -u "$BEXHOMA_USER:$BEXHOMA_PASSWORD" -XPUT \
            -H "Expect:100-continue" -H "column_separator:|" -H "timeout:$STARROCKS_LOAD_TIMEOUT" \
            "${HEADER_COLUMNS[@]}" -T $FILE \
            "http://$BEXHOMA_HOST:$STARROCKS_HTTP_PORT/api/$BEXHOMA_DATABASE/$TABLE/_stream_load" &> /tmp/OUTPUT.txt
        EXITCODE=$?
        cat /tmp/OUTPUT.txt
        echo
        STATUS=$(jq -r '.Status // empty' /tmp/OUTPUT.txt 2>/dev/null)
        LOADED=$(jq -r '.NumberLoadedRows // empty' /tmp/OUTPUT.txt 2>/dev/null)
        # Publish Timeout: committed, visible a moment later
        if test $EXITCODE -eq 0 && { [ "$STATUS" = "Success" ] || [ "$STATUS" = "Publish Timeout" ]; } && [ "$LOADED" = "$LINES" ]
        then
            echo "RF1 ok at $TABLE of set $K ($STATUS, $LOADED rows)"
            echo "BEXHOMA_INGEST:rf1-$TABLE-$K:$LINES:$LOADED:ok"
        else
            echo "RF1 failed at $TABLE of set $K (curl exit code $EXITCODE, status '$STATUS', $LOADED of $LINES rows)"
            echo "BEXHOMA_INGEST:rf1-$TABLE-$K:$LINES:$LOADED:failed"
            FAILED="$FAILED RF1:$TABLE:$K"
        fi
    done

    #### RF2: delete orders identified in delete file, lineitem first ####
    # order keys in the file; a DELETE of a Duplicate Key table writes a delete predicate and
    # reports no row count
    echo "RF2: deleting rows from delete.$K ($(wc -l < $destination_raw/delete.$K) order keys in the file)"
    RF2_RESULT=ok
    KEY_CHUNKS=/tmp/keys.$K.
    split -l $KEYS_PER_DELETE $destination_raw/delete.$K $KEY_CHUNKS
    for CHUNK in ${KEY_CHUNKS}*; do
        KEYS=$(paste -sd, $CHUNK)
        $SQL -e "DELETE FROM lineitem WHERE l_orderkey IN ($KEYS)"
        if test $? -ne 0
        then
            echo "RF2 failed at lineitem of set $K ($CHUNK)"
            FAILED="$FAILED RF2:lineitem:$K"
            RF2_RESULT=failed
        fi
        $SQL -e "DELETE FROM orders WHERE o_orderkey IN ($KEYS)"
        if test $? -ne 0
        then
            echo "RF2 failed at orders of set $K ($CHUNK)"
            FAILED="$FAILED RF2:orders:$K"
            RF2_RESULT=failed
        fi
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
# no retry on failure: a repeated RF1 would insert the rows twice into a Duplicate Key table
if test -n "$FAILED"
then
    echo "Refresh stream failed:$FAILED"
    exit 1
fi
exit 0
