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
echo "BEXHOMA_VOLUME:$BEXHOMA_VOLUME"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"

######################## Show more parameters ########################
BEXHOMA_CHILD=$(cat /tmp/tpch/BEXHOMA_CHILD )
echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
echo "SF:$SF"

######################## Data-job suffix for parallel-loading-job keys ########################
# Always set by Python, even for a single loader entry — no conditional needed.
BEXHOMA_DATA_JOB="${BEXHOMA_DATA_JOB:-1}"

######################## Read per-pod config from Redis ########################
BEXHOMA_POD_CONFIG_KEY="bexhoma-loading-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT-$BEXHOMA_EXPERIMENT_RUN-$BEXHOMA_DATA_JOB-config-$BEXHOMA_CHILD"
echo "Querying per-pod config at $BEXHOMA_POD_CONFIG_KEY"
BEXHOMA_POD_CONFIG_JSON="$(redis-cli -h 'bexhoma-messagequeue' get "$BEXHOMA_POD_CONFIG_KEY")"
if [ -z "$BEXHOMA_POD_CONFIG_JSON" ] || [ "$BEXHOMA_POD_CONFIG_JSON" = "nil" ]; then
    echo "No per-pod config found in Redis."
else
    eval "$(echo "$BEXHOMA_POD_CONFIG_JSON" \
      | tr -d '{}' \
      | tr ',' '\n' \
      | awk 'BEGIN{FS="\""} NF>=4 && $2!="" {print "export BEXHOMA_POD_"$2"=\""$4"\""; print "echo \"BEXHOMA_POD_"$2"="$4"\""}')"
fi

######################## Destination of raw data ########################
if test $STORE_RAW_DATA -gt 0
then
    # store in (distributed) file system
    if test $BEXHOMA_NUM_PODS -gt 1
    then
        destination_raw=/bexhoma-data/tpch/SF$SF/$BEXHOMA_NUM_PODS/$BEXHOMA_CHILD
    else
        destination_raw=/bexhoma-data/tpch/SF$SF
    fi
else
    # only store locally, same folders as the generator
    if test $BEXHOMA_NUM_PODS -gt 1
    then
        destination_raw=/tmp/tpch/SF$SF/$BEXHOMA_NUM_PODS/$BEXHOMA_CHILD
    else
        destination_raw=/tmp/tpch/SF$SF
    fi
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

######################## Add login parameters for MonetDB ########################
#cd /tmp/tpch/
echo "user=monetdb
password=monetdb" > /tmp/.monetdb
export DOTMONETDBFILE=/tmp/.monetdb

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

######################## Wait until all pods of experiment are ready ########################
if [ "$BEXHOMA_TENANT_BY" = "container" ]; then
    if test $BEXHOMA_SYNCH_LOAD -gt 0
    then
        echo "Decrementing experiment counter bexhoma-loader-podcount-exp-$BEXHOMA_EXPERIMENT"
        bexhoma_wait_for_pods "bexhoma-loader-podcount-exp-$BEXHOMA_EXPERIMENT" "experiment"
    fi
fi

######################## Start measurement of time ########################
bexhoma_start_epoch=$(date -u +%s)
SECONDS_START=$SECONDS
echo "Start $SECONDS_START seconds"

######################## Execute loading ###################
# shuffled
#for i in `ls *tbl* | shuf`; do
# ordered
FAILED_TABLES=""
for i in *tbl*; do
    basename=${i%.tbl*}
    wordcount=($(wc -l $i))
    lines=${wordcount[0]}
    # skip table if limit to other table is set
    if [ -z "${TPCH_TABLE}" ]
    then
        echo "table limit not set"
    elif [ "${TPCH_TABLE}" == "$basename" ]
    then
        echo "limit import to this table $TPCH_TABLE"
    else
        echo "limit import to other table $TPCH_TABLE"
        continue
    fi
    if [[ $basename == "nation" ]]
    then
        if test $BEXHOMA_CHILD -gt 1
        then
            continue
        fi
    fi
    if [[ $basename == "region" ]]
    then
        if test $BEXHOMA_CHILD -gt 1
        then
            continue
        fi
    fi
    #COMMAND="COPY $lines RECORDS INTO $basename FROM STDIN USING DELIMITERS '|','\\n','\"' NULL AS ''"
    COMMAND="COPY $lines RECORDS INTO $basename FROM STDIN USING DELIMITERS '|' NULL AS ''"
    echo "============================"
    echo "$COMMAND"
    #OUTPUT="$(mclient --host $BEXHOMA_HOST --database $BEXHOMA_DATABASE --port $BEXHOMA_PORT -s \"COPY $lines RECORDS INTO $basename FROM STDIN USING DELIMITERS '|' NULL AS ''\" - < $i)"

    # #848: retry only on known transient errors; any other answer (error, fewer rows)
    # fails this file, the pod exits 1 at the end; one BEXHOMA_INGEST line per file
    FAILED=1
    ATTEMPTS=0
    while [ $FAILED == 1 ] && [ $ATTEMPTS -lt 10 ]
    do
        FAILED=2
        ATTEMPTS=$((ATTEMPTS+1))
        SECONDS_START_FILE=$SECONDS
        echo "========== attempt $ATTEMPTS"
        time mclient --host $BEXHOMA_HOST --database $BEXHOMA_DATABASE --port $BEXHOMA_PORT -E UTF-8 -s "$COMMAND" - < $i &> /tmp/OUTPUT.txt
        DURATION=$((SECONDS-SECONDS_START_FILE))
        echo "Duration $DURATION seconds"
        OUTPUT=$(cat /tmp/OUTPUT.txt )
        echo "$OUTPUT"
        REPORTED=$(grep -oE '[0-9]+ affected rows?' /tmp/OUTPUT.txt | head -1 | cut -d' ' -f1)
        if [[ "$REPORTED" == "$lines" ]]; then echo "Import ok"; FAILED=0; fi
        if [[ $OUTPUT == *"ROLLBACK"* ]]; then echo "ROLLBACK occured"; FAILED=1; fi
        if [[ $OUTPUT == *"failed to start worker thread"* ]]; then echo "No worker thread"; FAILED=1; fi
        if [[ $OUTPUT == *"failed to start producer thread"* ]]; then echo "No producer thread"; FAILED=1; fi
        if [[ $OUTPUT == *"Challenge string is not valid, it is empty"* ]]; then echo "No Login possible"; FAILED=1; fi
        if [[ $FAILED == 1 ]]; then echo "Wait 1s before retrying"; sleep 1; fi
    done
    if [[ $FAILED == 0 ]]
    then
        echo "BEXHOMA_INGEST:$i:$lines:$lines:ok"
    else
        echo "Import failed at $basename ($i, expected $lines rows, reported ${REPORTED:-none})"
        echo "BEXHOMA_INGEST:$i:$lines:$REPORTED:failed"
        FAILED_TABLES="$FAILED_TABLES $i"
    fi
    #echo "COPY $lines RECORDS INTO $basename FROM '/tmp/$i' ON CLIENT DELIMITERS '|' NULL AS '';" >> load.sql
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
echo "BEXHOMA_VOLUME:$BEXHOMA_VOLUME"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"
echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
echo "SF:$SF"
echo "destination_raw:$destination_raw"

######################## Exit ###################
# #848: a file that failed fails the pod (and the loading job, backoffLimit 0)
if [ -n "$FAILED_TABLES" ]
then
    echo "Failed tables:$FAILED_TABLES"
    exit 1
fi
exit 0
