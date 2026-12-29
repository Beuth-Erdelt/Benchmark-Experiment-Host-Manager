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

######################## Show general parameters ########################
echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
echo "BEXHOMA_DATABASE:$BEXHOMA_DATABASE"
echo "BEXHOMA_SCHEMA:$BEXHOMA_SCHEMA"
echo "BEXHOMA_VOLUME:$BEXHOMA_VOLUME"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"
echo "SSB_SCHEMA_VARIANT:$SSB_SCHEMA_VARIANT"

######################## Show more parameters ########################
BEXHOMA_CHILD=$(cat /tmp/ssb/BEXHOMA_CHILD )
echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
echo "SF:$SF"
# BEXHOMA_PORT is the MySQL port of the SUT service (JDBC); Stream Load uses HTTP
echo "DORIS_HTTP_PORT:$DORIS_HTTP_PORT"
echo "DORIS_LOAD_TIMEOUT:$DORIS_LOAD_TIMEOUT"

######################## Data-job suffix for parallel-loading-job keys ########################
# Always set by Python, even for a single loader entry — no conditional needed.
BEXHOMA_DATA_JOB="${BEXHOMA_DATA_JOB:-1}"

######################## Destination of raw data ########################
# same folders as the generator: normal /bexhoma-data/ssb/SF<SF>[/<N>/<child>], flat .../flat[/<N>/<child>]
if test $STORE_RAW_DATA -gt 0
then
    base_raw=/bexhoma-data/ssb/SF$SF
else
    base_raw=/tmp/ssb/SF$SF
fi
if test $BEXHOMA_NUM_PODS -gt 1
then
    part_raw=/$BEXHOMA_NUM_PODS/$BEXHOMA_CHILD
else
    part_raw=""
fi
if [ "$SSB_SCHEMA_VARIANT" = "flat" ]
then
    destination_raw=$base_raw/flat$part_raw
else
    destination_raw=$base_raw$part_raw
fi
echo "destination_raw:$destination_raw"
cd $destination_raw

######################## Show generated files ########################
echo "Found these files:"
ls $destination_raw/*tbl* -lh

######################## Fail if there is nothing to load ########################
# Before waiting for the other pods, so no pod loads a part of the data
shopt -s nullglob
raw_files=("$destination_raw"/*tbl*)
shopt -u nullglob
if [ ${#raw_files[@]} -eq 0 ]; then
    echo "FATAL: no files to load in $destination_raw"
    exit 1
fi

######################## Wait until all pods of job are ready ########################
if test $BEXHOMA_SYNCH_LOAD -gt 0
then
    echo "Decrementing job counter bexhoma-loader-podcount-job-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT-$BEXHOMA_DATA_JOB"
    bexhoma_wait_for_pods "bexhoma-loader-podcount-job-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT-$BEXHOMA_DATA_JOB" "job"
fi

######################## Wait until all pods of round are ready ########################
if test $BEXHOMA_SYNCH_LOAD -gt 0
then
    echo "Decrementing round counter bexhoma-loader-podcount-round-$BEXHOMA_CONFIGURATION-$BEXHOMA_EXPERIMENT"
    bexhoma_wait_for_pods "bexhoma-loader-podcount-round-$BEXHOMA_CONFIGURATION-$BEXHOMA_EXPERIMENT" "round"
fi

######################## Start measurement of time ########################
bexhoma_start_epoch=$(date -u +%s)
SECONDS_START=$SECONDS
echo "Start $SECONDS_START seconds"

######################## Execute loading ###################
# the fact tables list lo_orderdate first (the sort key is the first columns of a table), so
# the file order of their columns is named
COLUMNS_lineorder="lo_orderkey,lo_linenumber,lo_custkey,lo_partkey,lo_suppkey,lo_orderdate,lo_orderpriority,lo_shippriority,lo_quantity,lo_extendedprice,lo_ordtotalprice,lo_discount,lo_revenue,lo_supplycost,lo_tax,lo_commitdate,lo_shipmode"
COLUMNS_lineorder_flat="$COLUMNS_lineorder,c_name,c_address,c_city,c_nation,c_region,c_phone,c_mktsegment,s_name,s_address,s_city,s_nation,s_region,s_phone,p_name,p_mfgr,p_category,p_brand1,p_color,p_type,p_size,p_container"
# file -> table: date.tbl -> dates (date is a reserved word), lineorder.tbl.<k> -> lineorder;
# the dimensions are only in the folder of child 1 (see generator.sh)
FAILED_TABLES=""
for i in *tbl*; do
    basename=${i%.tbl*}
    if [[ $basename == "date" ]]
    then
        table=dates
    else
        table=$basename
    fi
    # skip table if limit to other table is set
    if [ -z "${SSB_TABLE}" ]
    then
        echo "table limit not set"
    elif [ "${SSB_TABLE}" == "$table" ]
    then
        echo "limit import to this table $SSB_TABLE"
    else
        echo "skipping $table, import is limited to other table ($SSB_TABLE)"
        continue
    fi
    wordcount=($(wc -l $i))
    lines=${wordcount[0]}
    echo "============================"
    echo "Stream Load $i into $BEXHOMA_DATABASE.$table ($lines lines)"
    SECONDS_START_TABLE=$SECONDS
    # Stream Load: one HTTP PUT per file, a single transaction (all rows or none);
    # '|'-separated without trailing '|'; double quotes are data, not CSV quoting.
    # A frontend answers with a redirect to a backend, which curl follows with the
    # credentials (--location-trusted); max_filter_ratio 0 (default) fails the whole
    # file on one bad row. The answer is JSON with Status and NumberLoadedRows.
    columns_var="COLUMNS_$table"
    HEADER_COLUMNS=()
    if [ -n "${!columns_var}" ]
    then
        HEADER_COLUMNS=(-H "columns:${!columns_var}")
    fi
    time curl --location-trusted -sS -u "$BEXHOMA_USER:$BEXHOMA_PASSWORD" -XPUT \
        -H "Expect:100-continue" -H "column_separator:|" -H "timeout:$DORIS_LOAD_TIMEOUT" \
        "${HEADER_COLUMNS[@]}" -T $i \
        "http://$BEXHOMA_HOST:$DORIS_HTTP_PORT/api/$BEXHOMA_DATABASE/$table/_stream_load" &> /tmp/OUTPUT.txt
    EXITCODE=$?
    cat /tmp/OUTPUT.txt
    echo
    DURATION=$((SECONDS-SECONDS_START_TABLE))
    echo "Duration $DURATION seconds"
    STATUS=$(jq -r '.Status // empty' /tmp/OUTPUT.txt 2>/dev/null)
    LOADED=$(jq -r '.NumberLoadedRows // empty' /tmp/OUTPUT.txt 2>/dev/null)
    # Publish Timeout: committed, visible a moment later
    # all lines of the file must be loaded; with max_filter_ratio 0 a bad row already fails
    # the file, the count does not rely on that default
    if test $EXITCODE -eq 0 && { [ "$STATUS" = "Success" ] || [ "$STATUS" = "Publish Timeout" ]; } && [ "$LOADED" = "$lines" ]
    then
        echo "Import ok ($STATUS, $LOADED rows)"
        echo "BEXHOMA_INGEST:$i:$lines:$LOADED:ok"
    else
        # no retry: the transaction is rolled back, but a retry could double a committed one
        echo "Import failed at $table (curl exit code $EXITCODE, status '$STATUS', $LOADED of $lines rows)"
        echo "BEXHOMA_INGEST:$i:$lines:$LOADED:failed"
        FAILED_TABLES="$FAILED_TABLES $table"
    fi
done

######################## End measurement of time ########################
bexhoma_end_epoch=$(date -u +%s)
SECONDS_END=$SECONDS
echo "End $SECONDS_END seconds"

DURATION=$((SECONDS_END-SECONDS_START))
echo "Duration $DURATION seconds"

######################## Show timing information ###################
echo "Loading done"

DATEANDTIME=$(date '+%d.%m.%Y %H:%M:%S');
echo "NOW: $DATEANDTIME"

SECONDS_END_SCRIPT=$SECONDS
DURATION_SCRIPT=$((SECONDS_END_SCRIPT-SECONDS_START_SCRIPT))
echo "Duration $DURATION_SCRIPT seconds (script total)"
echo "BEXHOMA_DURATION:$DURATION_SCRIPT"
echo "BEXHOMA_START:$bexhoma_start_epoch"
echo "BEXHOMA_END:$bexhoma_end_epoch"

######################## Parameters summary ########################
echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
echo "BEXHOMA_DATABASE:$BEXHOMA_DATABASE"
echo "BEXHOMA_SCHEMA:$BEXHOMA_SCHEMA"
echo "BEXHOMA_VOLUME:$BEXHOMA_VOLUME"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"
echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
echo "SF:$SF"
echo "SSB_SCHEMA_VARIANT:$SSB_SCHEMA_VARIANT"
echo "destination_raw:$destination_raw"

######################## Exit ###################
if [ -n "$FAILED_TABLES" ]
then
    echo "Failed tables:$FAILED_TABLES"
    exit 1
fi
exit 0
