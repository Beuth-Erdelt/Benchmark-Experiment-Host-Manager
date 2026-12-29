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

################### Turn Some Parameters into Numbers ###################
BEXHOMA_CHILD=${BEXHOMA_CHILD//[^0-9]/}
BEXHOMA_TENANT_NUM=${BEXHOMA_TENANT_NUM//[^0-9]/}

######################## Show general parameters ########################
BEXHOMA_DATABASE_INITIAL="$BEXHOMA_DATABASE"
BEXHOMA_SCHEMA_INITIAL="$BEXHOMA_SCHEMA"
echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
echo "BEXHOMA_DATABASE_INITIAL:$BEXHOMA_DATABASE_INITIAL"
echo "BEXHOMA_SCHEMA_INITIAL:$BEXHOMA_SCHEMA_INITIAL"
echo "BEXHOMA_VOLUME:$BEXHOMA_VOLUME"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"
echo "BEXHOMA_TENANT_NUM:$BEXHOMA_TENANT_NUM"
echo "BEXHOMA_TENANT_BY:$BEXHOMA_TENANT_BY"

######################## Show more parameters ########################
BEXHOMA_CHILD=$(cat /tmp/tpch/BEXHOMA_CHILD )
BEXHOMA_CHILD_INITIAL="$BEXHOMA_CHILD"
echo "BEXHOMA_CHILD_INITIAL:$BEXHOMA_CHILD_INITIAL"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
echo "SF:$SF"

######################## Data-job suffix for parallel-loading-job keys ########################
# Always set by Python (see LoadingCoordinator.start_pod()), even for a single
# loader entry, so this key suffix is unconditional here — no "only if there's
# more than one entry" branch to forget. Default covers manual/standalone runs.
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

######################## Multi-Tenant parameters ########################
BEXHOMA_NUM_PODS_TMP=$BEXHOMA_NUM_PODS
BEXHOMA_CHILD_TMP=$BEXHOMA_CHILD
if [ "$BEXHOMA_TENANT_BY" = "schema" ]; then
    echo "BEXHOMA_TENANT_BY is schema"
    #BEXHOMA_NUM_PODS=1
    BEXHOMA_NUM_PODS=$(( BEXHOMA_NUM_PODS / BEXHOMA_TENANT_NUM ))
    BEXHOMA_NUM_PODS_TENANT="$BEXHOMA_NUM_PODS"
    #BEXHOMA_CHILD=$(( ( BEXHOMA_CHILD - 1 ) % BEXHOMA_TENANT_NUM + 1 ))
    #SCHEMA_INDEX=$(( ( BEXHOMA_CHILD - 1 ) / BEXHOMA_TENANT_NUM ))
    SCHEMA_INDEX=$(( ( BEXHOMA_CHILD - 1 ) % BEXHOMA_TENANT_NUM ))
    BEXHOMA_CHILD=$(( ( BEXHOMA_CHILD - 1 ) / BEXHOMA_TENANT_NUM + 1 ))
    BEXHOMA_SCHEMA="tenant_${SCHEMA_INDEX}"
    #BEXHOMA_SCHEMA="tenant_$((BEXHOMA_CHILD - 1))"
    BEXHOMA_TENANT_ID=$SCHEMA_INDEX
    echo "BEXHOMA_TENANT_ID:$BEXHOMA_TENANT_ID"
    echo "SCHEMA_INDEX:$SCHEMA_INDEX"
    echo "BEXHOMA_DATABASE:$BEXHOMA_DATABASE"
    echo "BEXHOMA_SCHEMA:$BEXHOMA_SCHEMA"
    echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
    echo "BEXHOMA_NUM_PODS_TENANT:$BEXHOMA_NUM_PODS_TENANT"
elif [ "$BEXHOMA_TENANT_BY" = "database" ]; then
    echo "BEXHOMA_TENANT_BY is database"
    #BEXHOMA_NUM_PODS=1
    BEXHOMA_NUM_PODS=$(( BEXHOMA_NUM_PODS / BEXHOMA_TENANT_NUM ))
    BEXHOMA_NUM_PODS_TENANT="$BEXHOMA_NUM_PODS"
    #BEXHOMA_CHILD=$(( ( BEXHOMA_CHILD - 1 ) % BEXHOMA_TENANT_NUM + 1 ))
    #DB_INDEX=$(( ( BEXHOMA_CHILD - 1 ) / BEXHOMA_TENANT_NUM ))
    DB_INDEX=$(( ( BEXHOMA_CHILD - 1 ) % BEXHOMA_TENANT_NUM ))
    BEXHOMA_CHILD=$(( ( BEXHOMA_CHILD - 1 ) / BEXHOMA_TENANT_NUM + 1 ))
    BEXHOMA_DATABASE="tenant_${DB_INDEX}"
    #BEXHOMA_DATABASE="tenant_$((BEXHOMA_CHILD - 1))"
    BEXHOMA_TENANT_ID=$DB_INDEX
    echo "BEXHOMA_TENANT_ID:$BEXHOMA_TENANT_ID"
    echo "DB_INDEX:$DB_INDEX"
    echo "BEXHOMA_DATABASE:$BEXHOMA_DATABASE"
    echo "BEXHOMA_SCHEMA:$BEXHOMA_SCHEMA"
    echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
    echo "BEXHOMA_NUM_PODS_TENANT:$BEXHOMA_NUM_PODS_TENANT"
elif [ "$BEXHOMA_TENANT_BY" = "container" ]; then
    echo "BEXHOMA_TENANT_BY is container"
    echo "BEXHOMA_DATABASE:$BEXHOMA_DATABASE"
    echo "BEXHOMA_SCHEMA:$BEXHOMA_SCHEMA"
    echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
    echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
else
    echo "BEXHOMA_TENANT_BY is not set"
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
    # only store locally
    if test $BEXHOMA_NUM_PODS -gt 1
    then
        #destination_raw=/bexhoma-data/tpch/SF$SF/$BEXHOMA_NUM_PODS/$BEXHOMA_CHILD
        destination_raw=/tmp/tpch/SF$SF/$BEXHOMA_NUM_PODS/$BEXHOMA_CHILD
    else
        #destination_raw=/bexhoma-data/tpch/SF$SF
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

######################## Multi-Tenant parameters ########################
BEXHOMA_NUM_PODS=$BEXHOMA_NUM_PODS_TMP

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

######################## Multi-Tenant parameters ########################
#BEXHOMA_NUM_PODS=1

######################## Start measurement of time ########################
bexhoma_start_epoch=$(date -u +%s)
SECONDS_START=$SECONDS
echo "Start $SECONDS_START seconds"

######################## Execute loading ###################
# SQL*Loader (sqlldr of the Instant Client tools), conventional path: several loader
# pods may load into the same table at the same time (a direct path load locks the
# table), and the primary keys of initschema-tpch.sql are maintained row by row.
# One commit per ROWS rows; ERRORS=0 stops at the first bad row (the row count
# check would catch it too). The generator strips the trailing '|' (TRANSFORM_RAW_DATA=1).
# The schema is BEXHOMA_DATABASE (Oracle: schema = user) unless BEXHOMA_SCHEMA is set.
if [ -z "$BEXHOMA_SCHEMA" ]; then BEXHOMA_SCHEMA_LOAD=$BEXHOMA_DATABASE; else BEXHOMA_SCHEMA_LOAD=$BEXHOMA_SCHEMA; fi
# password in a parameter file, not on the command line (ps)
umask 077
echo "userid=$BEXHOMA_USER/\"$BEXHOMA_PASSWORD\"@//$BEXHOMA_HOST:$BEXHOMA_PORT/$ORACLE_SERVICE" > /tmp/sqlldr.par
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
        echo "skipping $basename, import is limited to other table ($TPCH_TABLE)"
        continue
    fi
    # only the first pod (of each tenant) loads the reference tables
    if [[ $basename == "nation" ]] || [[ $basename == "region" ]]
    then
        if [ "$BEXHOMA_CHILD" -gt 1 ]; then
            continue
        fi
    fi
    echo "============================"
    echo "sqlldr $BEXHOMA_SCHEMA_LOAD.$basename from $i"
    sed "s/BEXHOMA_TABLE/$BEXHOMA_SCHEMA_LOAD.$basename/" /tmp/ctl/$basename.ctl > /tmp/$basename.ctl

    # #848: retry only on known transient errors (no connection); any other answer
    # (error, fewer rows) fails this file, the pod exits 1 at the end; one BEXHOMA_INGEST line per file
    FAILED=1
    ATTEMPTS=0
    while [ $FAILED == 1 ] && [ $ATTEMPTS -lt 10 ]
    do
        FAILED=2
        ATTEMPTS=$((ATTEMPTS+1))
        SECONDS_START_FILE=$SECONDS
        echo "========== attempt $ATTEMPTS"
        rm -f /tmp/$basename.log /tmp/$basename.bad
        time sqlldr parfile=/tmp/sqlldr.par control=/tmp/$basename.ctl data="$i" log=/tmp/$basename.log bad=/tmp/$basename.bad errors=0 rows=50000 bindsize=20000000 readsize=20000000 silent=header,feedback &> /tmp/OUTPUT.txt
        SQLLDR_RC=$?
        DURATION=$((SECONDS-SECONDS_START_FILE))
        echo "Duration $DURATION seconds, exit code $SQLLDR_RC"
        cat /tmp/OUTPUT.txt
        # the log reports "<n> Rows successfully loaded." (indented)
        grep -E 'Rows? (successfully loaded|not loaded)|^(ORA|SQL\*Loader)-[0-9]+' /tmp/$basename.log 2>/dev/null
        REPORTED=$(grep -oE '[0-9]+ Rows? successfully loaded' /tmp/$basename.log 2>/dev/null | head -1 | cut -d' ' -f1)
        if [ "$SQLLDR_RC" == "0" ] && [[ "$REPORTED" == "$lines" ]]; then echo "Import ok"; FAILED=0;
        elif [ -z "$REPORTED" ] && grep -qE 'ORA-12541|ORA-12514|ORA-12528|ORA-12537|ORA-12170|ORA-01033|ORA-01109' /tmp/OUTPUT.txt /tmp/$basename.log 2>/dev/null; then FAILED=1; fi
        if [[ $FAILED == 1 ]]; then echo "Wait 5s before retrying"; sleep 5; fi
    done
    if [[ $FAILED == 0 ]]
    then
        echo "BEXHOMA_INGEST:$i:$lines:$lines:ok"
    else
        echo "Import failed at $basename ($i, expected $lines rows, reported ${REPORTED:-none})"
        echo "BEXHOMA_INGEST:$i:$lines:$REPORTED:failed"
        FAILED_TABLES="$FAILED_TABLES $i"
    fi
done
rm -f /tmp/sqlldr.par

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
echo "BEXHOMA_DATABASE_INITIAL:$BEXHOMA_DATABASE_INITIAL"
echo "BEXHOMA_DATABASE:$BEXHOMA_DATABASE"
echo "BEXHOMA_SCHEMA_INITIAL:$BEXHOMA_SCHEMA_INITIAL"
echo "BEXHOMA_SCHEMA:$BEXHOMA_SCHEMA"
echo "BEXHOMA_VOLUME:$BEXHOMA_VOLUME"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"
echo "BEXHOMA_TENANT_NUM:$BEXHOMA_TENANT_NUM"
echo "BEXHOMA_TENANT_BY:$BEXHOMA_TENANT_BY"
echo "BEXHOMA_CHILD_INITIAL:$BEXHOMA_CHILD_INITIAL"
echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
echo "BEXHOMA_NUM_PODS_TENANT:$BEXHOMA_NUM_PODS_TENANT"
echo "SF:$SF"
echo "BEXHOMA_TENANT_ID:$BEXHOMA_TENANT_ID"
echo "destination_raw:$destination_raw"

######################## Exit ###################
# #848: a file that failed fails the pod (and the loading job, backoffLimit 0)
if [ -n "$FAILED_TABLES" ]
then
    echo "Failed tables:$FAILED_TABLES"
    exit 1
fi
exit 0
