#!/bin/bash

######################## Start timing ########################
DATEANDTIME=$(date '+%d.%m.%Y %H:%M:%S');
echo "NOW: $DATEANDTIME"
SECONDS_START_SCRIPT=$SECONDS

######################## Show general parameters ########################
echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
echo "BEXHOMA_DATABASE:$BEXHOMA_DATABASE"
echo "BEXHOMA_VOLUME:$BEXHOMA_VOLUME"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
echo "SF:$SF"
echo "TRINO_SOURCE_CATALOG:$TRINO_SOURCE_CATALOG"
echo "TRINO_TARGET_CATALOG:$TRINO_TARGET_CATALOG"

######################## Data-job suffix for parallel-loading-job keys ########################
BEXHOMA_DATA_JOB="${BEXHOMA_DATA_JOB:-1}"

######################## Trino client ########################
# Runs the statement in $1 with Trino's REST protocol: a POST, then a GET per nextUri until there is
# none. Rows go to /tmp/rows (one JSON array per line), the number of written rows to UPDATE_COUNT.
# Only the GETs are retried: a repeated POST could insert the rows twice.
trino() {
    UPDATE_COUNT=""
    : > /tmp/rows
    printf '%s' "$1" > /tmp/statement.sql
    if ! curl -sS --fail-with-body -X POST -H "X-Trino-User: $BEXHOMA_USER" -H "X-Trino-Source: bexhoma-loader" \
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

######################## Wait until all pods of job are ready ########################
if test $BEXHOMA_SYNCH_LOAD -gt 0
then
    echo "Decrementing job counter bexhoma-loader-podcount-job-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT-$BEXHOMA_DATA_JOB"
    redis-cli -h 'bexhoma-messagequeue' decr "bexhoma-loader-podcount-job-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT-$BEXHOMA_DATA_JOB"
    while : ; do
        PODS_MISSING="$(redis-cli -h 'bexhoma-messagequeue' get bexhoma-loader-podcount-job-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT-$BEXHOMA_DATA_JOB)"
        echo "Pods still missing in job: $PODS_MISSING"
        if [[ "$PODS_MISSING" =~ ^-?[0-9]+$ ]] && test "$PODS_MISSING" -le 0
        then
            echo "OK, all pods in job are ready."
            break
        else
            sleep 1
        fi
    done
fi

######################## Wait until all pods of round are ready ########################
if test $BEXHOMA_SYNCH_LOAD -gt 0
then
    echo "Decrementing round counter bexhoma-loader-podcount-round-$BEXHOMA_CONFIGURATION-$BEXHOMA_EXPERIMENT"
    redis-cli -h 'bexhoma-messagequeue' decr "bexhoma-loader-podcount-round-$BEXHOMA_CONFIGURATION-$BEXHOMA_EXPERIMENT"
    while : ; do
        PODS_MISSING="$(redis-cli -h 'bexhoma-messagequeue' get bexhoma-loader-podcount-round-$BEXHOMA_CONFIGURATION-$BEXHOMA_EXPERIMENT)"
        echo "Pods still missing in round: $PODS_MISSING"
        if [[ "$PODS_MISSING" =~ ^-?[0-9]+$ ]] && test "$PODS_MISSING" -le 0
        then
            echo "OK, all pods in round are ready."
            break
        else
            sleep 1
        fi
    done
fi

######################## Start measurement of time ########################
bexhoma_start_epoch=$(date -u +%s)
SECONDS_START=$SECONDS
echo "Start $SECONDS_START seconds"

######################## Execute loading ###################
# INSERT INTO <table> SELECT from Trino's built-in generator (catalog tpch or tpcds): the workers
# generate the rows and write the files, this pod only sends the statements. A second loader pod
# would insert everything again.
FAILED_TABLES=""
if test $BEXHOMA_NUM_PODS -gt 1
then
    echo "Trino is loaded by one pod only, not by $BEXHOMA_NUM_PODS"
    exit 1
fi
TARGET="$TRINO_TARGET_CATALOG.information_schema"
if ! trino "SELECT table_name FROM $TARGET.tables WHERE table_schema = '$BEXHOMA_DATABASE' AND table_type = 'BASE TABLE' ORDER BY table_name"
then
    exit 1
fi
TABLES=$(jq -r '.[0]' /tmp/rows)
if [ -z "$TABLES" ]
then
    echo "No tables in $TRINO_TARGET_CATALOG.$BEXHOMA_DATABASE"
    exit 1
fi
for basename in $TABLES; do
    if [ -n "$TRINO_TABLE" ] && [ "$TRINO_TABLE" != "$basename" ]
    then
        echo "limit import to other table $TRINO_TABLE"
        continue
    fi
    echo "============================"
    echo "INSERT INTO $TRINO_TARGET_CATALOG.$BEXHOMA_DATABASE.$basename from $TRINO_SOURCE_CATALOG.sf$SF"
    SECONDS_START_TABLE=$SECONDS
    WRITTEN=""
    FOUND=""
    STATE=failed
    # columns of the table by name, cast to its types; CHAR of the generator is padded with blanks.
    # An empty string is NULL, as in the files of dsdgen (t_meal_time).
    # The types are the same for every scale factor, and schema tiny is always listed
    # Two columns of TPC-DS have another name in the generator
    if trino "SELECT array_join(array_agg('\"' || t.column_name || '\"' ORDER BY t.ordinal_position), ', '),
            array_join(array_agg(CASE WHEN s.data_type LIKE '%char%' THEN 'nullif(rtrim(CAST(\"' || s.column_name || '\" AS varchar)), '''')'
                ELSE 'CAST(\"' || s.column_name || '\" AS ' || t.data_type || ')' END ORDER BY t.ordinal_position), ', '),
            count(*) - count(s.column_name)
        FROM $TARGET.columns t LEFT JOIN (SELECT * FROM $TRINO_SOURCE_CATALOG.information_schema.columns
            WHERE table_schema = 'tiny' AND table_name = '$basename') s ON s.column_name = CASE t.column_name
                WHEN 'c_last_review_date' THEN 'c_last_review_date_sk'
                WHEN 'p_response_target' THEN 'p_response_targe' ELSE t.column_name END
        WHERE t.table_schema = '$BEXHOMA_DATABASE' AND t.table_name = '$basename'"
    then
        COLUMNS=$(jq -r '.[0]' /tmp/rows)
        EXPRESSIONS=$(jq -r '.[1]' /tmp/rows)
        MISSING=$(jq -r '.[2]' /tmp/rows)
        if [ "$MISSING" != "0" ]
        then
            echo "The generator lacks $MISSING columns of $basename"
        elif trino "INSERT INTO $TRINO_TARGET_CATALOG.$BEXHOMA_DATABASE.$basename ($COLUMNS) SELECT $EXPRESSIONS FROM $TRINO_SOURCE_CATALOG.\"sf$SF\".$basename"
        then
            WRITTEN=$UPDATE_COUNT
            # what the INSERT reports must be what the table has
            if trino "SELECT count(*) FROM $TRINO_TARGET_CATALOG.$BEXHOMA_DATABASE.$basename"
            then
                FOUND=$(jq -r '.[0]' /tmp/rows)
            fi
            if [ -n "$WRITTEN" ] && [ "$WRITTEN" = "$FOUND" ] && test "$FOUND" -gt 0
            then
                STATE=ok
            fi
        fi
    fi
    DURATION=$((SECONDS-SECONDS_START_TABLE))
    echo "Duration $DURATION seconds"
    echo "Import $STATE ($WRITTEN rows written, $FOUND rows in the table)"
    echo "BEXHOMA_INGEST:$basename:$WRITTEN:$FOUND:$STATE"
    if [ "$STATE" != "ok" ]
    then
        # no retry: the INSERT may have been committed
        FAILED_TABLES="$FAILED_TABLES $basename"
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

######################## Exit ###################
if [ -n "$FAILED_TABLES" ]
then
    echo "Failed tables:$FAILED_TABLES"
    exit 1
fi
exit 0
