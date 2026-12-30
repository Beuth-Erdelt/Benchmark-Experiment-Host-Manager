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
bexhoma_start_epoch=$(date -u +%s)
DATEANDTIME=$(date '+%d.%m.%Y %H:%M:%S');
echo "$DATEANDTIME"
SECONDS_START_SCRIPT=$SECONDS

######################## Show general parameters ########################
echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
echo "BEXHOMA_EXPERIMENT:$BEXHOMA_EXPERIMENT"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"

######################## Test Run ########################
# This runs TPC-DS against MonetDB at localhost
# usage: docker run --rm --network host -e DBMSBENCHMARKER_TESTRUN=1 bexhoma/benchmarker_dbmsbenchmarker:v0.14.6
if test "$DBMSBENCHMARKER_TESTRUN" != "0"
then
    python ./benchmark.py -f tpc-ds -e yes -b run
    exit 0
fi

######################## Wait for synched starting time ########################
echo "benchmark started at $BEXHOMA_TIME_NOW"
echo "benchmark should wait until $BEXHOMA_TIME_START"
if test "$BEXHOMA_TIME_START" != "0"
then
    benchmark_start_epoch=$(date -u -d "$BEXHOMA_TIME_NOW" +%s)
    echo "that is $benchmark_start_epoch"

    TZ=UTC printf -v current_epoch '%(%Y-%m-%d %H:%M:%S)T\n' -1
    echo "now is $current_epoch"
    current_epoch=$(date -u +%s)
    echo "that is $current_epoch"
    target_epoch=$(date -u -d "$BEXHOMA_TIME_START" +%s)
    echo "wait until $BEXHOMA_TIME_START"
    echo "that is $target_epoch"
    sleep_seconds=$(( $target_epoch - $current_epoch ))
    echo "that is wait $sleep_seconds seconds"

    if test $sleep_seconds -lt 0
    then
        echo "FATAL: start time has already passed"
        exit 1
    fi

    sleep $sleep_seconds
    bexhoma_start_epoch=$(date -u +%s)
else
    echo "ignore that start time"
fi

######################## Make sure result folder exists ########################
mkdir -p /results/$BEXHOMA_EXPERIMENT

######################## Get number of client in job queue ########################
echo "Querying message queue bexhoma-benchmarker-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT"
BEXHOMA_CHILD="$(redis-cli -h 'bexhoma-messagequeue' lpop bexhoma-benchmarker-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT)"
if [ -z "$BEXHOMA_CHILD" ]
then
    # bexhoma fills the queue with 1..parallelism before every job, also for one pod.
    # Empty means a pod Kubernetes started again (backoffLimit) after one of its pods
    # failed, or Redis is unreachable. Running as child 1 would run that child twice
    # and leave the failed pod's child out, so fail the pod instead.
    echo "FATAL: no child number in message queue bexhoma-benchmarker-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT (queue empty or Redis unreachable)"
    exit 1
else
    echo "Found entry number $BEXHOMA_CHILD in message queue."
fi

######################## Read per-pod config from Redis ########################
BEXHOMA_POD_CONFIG_KEY="bexhoma-benchmarker-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT-config-$BEXHOMA_CHILD"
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

######################## Adjust parameters for multi-tenant mode ########################
# Save originals so the pod-counting sync below uses the full pod count,
# then restore them afterwards for the actual benchmark invocation.
BEXHOMA_NUM_PODS_TMP=$BEXHOMA_NUM_PODS
BEXHOMA_CHILD_TMP=$BEXHOMA_CHILD
if [ "$BEXHOMA_TENANT_BY" = "schema" ]; then
    echo "BEXHOMA_TENANT_BY is schema"
    BEXHOMA_NUM_PODS=$(( BEXHOMA_NUM_PODS / BEXHOMA_TENANT_NUM ))
    BEXHOMA_CHILD=$(( BEXHOMA_CHILD % BEXHOMA_TENANT_NUM + 1 ))
    BEXHOMA_SCHEMA="tenant_$((BEXHOMA_CHILD - 1))"
    BEXHOMA_TENANT_ID=$((BEXHOMA_CHILD - 1))
    echo "BEXHOMA_TENANT_ID:$BEXHOMA_TENANT_ID"
    echo "BEXHOMA_DATABASE:$BEXHOMA_DATABASE"
    echo "BEXHOMA_SCHEMA:$BEXHOMA_SCHEMA"
    BEXHOMA_CHILD_TENANT="$BEXHOMA_CHILD"
    echo "BEXHOMA_CHILD_TENANT:$BEXHOMA_CHILD_TENANT"
    BEXHOMA_NUM_PODS_TENANT="$BEXHOMA_NUM_PODS"
    echo "BEXHOMA_NUM_PODS_TENANT:$BEXHOMA_NUM_PODS_TENANT"
elif [ "$BEXHOMA_TENANT_BY" = "database" ]; then
    echo "BEXHOMA_TENANT_BY is database"
    BEXHOMA_NUM_PODS=$(( BEXHOMA_NUM_PODS / BEXHOMA_TENANT_NUM ))
    BEXHOMA_CHILD=$(( BEXHOMA_CHILD % BEXHOMA_TENANT_NUM + 1 ))
    BEXHOMA_DATABASE="tenant_$((BEXHOMA_CHILD - 1))"
    BEXHOMA_TENANT_ID=$((BEXHOMA_CHILD - 1))
    echo "BEXHOMA_TENANT_ID:$BEXHOMA_TENANT_ID"
    echo "BEXHOMA_DATABASE:$BEXHOMA_DATABASE"
    echo "BEXHOMA_SCHEMA:$BEXHOMA_SCHEMA"
    BEXHOMA_CHILD_TENANT="$BEXHOMA_CHILD"
    echo "BEXHOMA_CHILD_TENANT:$BEXHOMA_CHILD_TENANT"
    BEXHOMA_NUM_PODS_TENANT="$BEXHOMA_NUM_PODS"
    echo "BEXHOMA_NUM_PODS_TENANT:$BEXHOMA_NUM_PODS_TENANT"
else
    echo "BEXHOMA_TENANT_BY is not set"
    echo "BEXHOMA_TENANT_ID:$BEXHOMA_TENANT_ID"
fi

######################## Restore original pod count for synchronisation ########################
# Pod counting must use the total number of pods across all tenants.
BEXHOMA_NUM_PODS=$BEXHOMA_NUM_PODS_TMP

######################## Wait until all pods of job are ready ########################
echo "Decrementing job counter bexhoma-benchmarker-podcount-job-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT"
bexhoma_wait_for_pods "bexhoma-benchmarker-podcount-job-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT" "job"

######################## Wait until all pods of round are ready ########################
echo "Decrementing round counter bexhoma-benchmarker-podcount-round-$BEXHOMA_EXPERIMENT_RUN-$BEXHOMA_CLIENT-$BEXHOMA_CONFIGURATION-$BEXHOMA_EXPERIMENT"
bexhoma_wait_for_pods "bexhoma-benchmarker-podcount-round-$BEXHOMA_EXPERIMENT_RUN-$BEXHOMA_CLIENT-$BEXHOMA_CONFIGURATION-$BEXHOMA_EXPERIMENT" "round"

######################## Wait until all pods of experiment are ready ########################
if [ "$BEXHOMA_TENANT_BY" = "container" ]; then
    echo "Decrementing experiment counter bexhoma-benchmarker-podcount-exp-$BEXHOMA_EXPERIMENT"
    bexhoma_wait_for_pods "bexhoma-benchmarker-podcount-exp-$BEXHOMA_EXPERIMENT" "experiment"
fi

######################## Restore per-tenant pod parameters for benchmark run ########################
BEXHOMA_CHILD=$BEXHOMA_CHILD_TMP
BEXHOMA_NUM_PODS=$BEXHOMA_NUM_PODS_TMP
echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
echo "SF:$SF"

######################## Start measurement of time ########################
SECONDS_START=$SECONDS
echo "Start $SECONDS_START seconds"
bexhoma_start_epoch=$(date -u +%s)
echo "Start at $bexhoma_start_epoch epoch seconds"

######################## Dev mode ########################
if test $DBMSBENCHMARKER_DEV -gt 0
then
    # dev environment
    git checkout --track origin/dev
    git pull
    git status
fi

######################## Convert Python boolean strings to shell integers ########################
# DBMSBENCHMARKER_SHUFFLE_QUERIES and DBMSBENCHMARKER_RECREATE_PARAMETER are set as
# Python booleans ('True'/'False') and must be converted for use as integer flags.
if test "$DBMSBENCHMARKER_SHUFFLE_QUERIES" == "True"
then
    DBMSBENCHMARKER_SHUFFLE_QUERIES=1
else
    DBMSBENCHMARKER_SHUFFLE_QUERIES=0
fi

if test "$DBMSBENCHMARKER_RECREATE_PARAMETER" == "True"
then
    DBMSBENCHMARKER_RECREATE_PARAMETER=1
else
    DBMSBENCHMARKER_RECREATE_PARAMETER=0
fi

if test "$DBMSBENCHMARKER_VERBOSE_EXPLAIN" == "True"
then
    DBMSBENCHMARKER_VERBOSE_EXPLAIN=1
else
    DBMSBENCHMARKER_VERBOSE_EXPLAIN=0
fi

if test "$DBMSBENCHMARKER_STORE_EXPLAIN" == "True"
then
    DBMSBENCHMARKER_STORE_EXPLAIN=1
else
    DBMSBENCHMARKER_STORE_EXPLAIN=0
fi

######################## Show more parameters ########################
echo "DBMSBENCHMARKER_SHUFFLE_QUERIES:$DBMSBENCHMARKER_SHUFFLE_QUERIES"
echo "DBMSBENCHMARKER_RECREATE_PARAMETER:$DBMSBENCHMARKER_RECREATE_PARAMETER"
echo "DBMSBENCHMARKER_VERBOSE_EXPLAIN:$DBMSBENCHMARKER_VERBOSE_EXPLAIN"
echo "DBMSBENCHMARKER_STORE_EXPLAIN:$DBMSBENCHMARKER_STORE_EXPLAIN"
# seconds to wait for the DBMS after a broken connection (e.g. the SUT restarted); 0 does not reconnect
DBMSBENCHMARKER_RECONNECT_WAIT=${DBMSBENCHMARKER_RECONNECT_WAIT:-300}
echo "DBMSBENCHMARKER_RECONNECT_WAIT:$DBMSBENCHMARKER_RECONNECT_WAIT"

######################## JDBC driver that is not part of the image ########################
# BEXHOMA_JAR_URL (from the parameters of the DBMS in cluster.config): the driver is
# downloaded at the start, for drivers whose license does not allow bexhoma to ship them
# in its public images (IBM Db2). BEXHOMA_JAR_SHA256 is checked if set.
if [ -n "$BEXHOMA_JAR_URL" ]
then
    JAR_TARGET="jars/$(basename "$BEXHOMA_JAR_URL")"
    if [ ! -s "$JAR_TARGET" ]
    then
        echo "Downloading JDBC driver $BEXHOMA_JAR_URL to $JAR_TARGET"
        for JAR_ATTEMPT in 1 2 3 4 5
        do
            wget -q -O "$JAR_TARGET" "$BEXHOMA_JAR_URL" && break
            rm -f "$JAR_TARGET"
            sleep 5
        done
    fi
    if [ ! -s "$JAR_TARGET" ]
    then
        echo "ERROR: cannot download JDBC driver $BEXHOMA_JAR_URL"
        exit 1
    fi
    if [ -n "$BEXHOMA_JAR_SHA256" ] && ! echo "$BEXHOMA_JAR_SHA256  $JAR_TARGET" | sha256sum -c -
    then
        echo "ERROR: checksum of $JAR_TARGET does not match BEXHOMA_JAR_SHA256"
        rm -f "$JAR_TARGET"
        exit 1
    fi
fi

######################## Show all jars ########################
ls jars -lh

######################## Wait for shared experiment config to be uploaded ########################
# The host uploads queries.config/connections.config to /results/$BEXHOMA_EXPERIMENT
# via an atomic rename (see clusters.py::Kubernetes.upload_file()) before this pod's
# Job is submitted, so on a later round there is always a previous complete version
# to read even if a fresh upload is still in flight. On the very first benchmarking
# round of an experiment there is no earlier version to fall back to, so a pod that
# starts fast enough can find nothing at all yet. Because the upload is atomic, the
# file is guaranteed complete the instant it exists, so a plain non-empty check
# (no parsing) is enough; poll for it instead of failing on the first miss.
CONFIG_WAIT_SECONDS=0
CONFIG_WAIT_TIMEOUT=60
while [ ! -s /results/$BEXHOMA_EXPERIMENT/queries.config ] || [ ! -s /results/$BEXHOMA_EXPERIMENT/connections.config ]; do
    if [ $CONFIG_WAIT_SECONDS -ge $CONFIG_WAIT_TIMEOUT ]; then
        echo "WARN: queries.config/connections.config still not found in /results/$BEXHOMA_EXPERIMENT after ${CONFIG_WAIT_TIMEOUT}s, proceeding anyway"
        break
    fi
    echo "Waiting for shared experiment config to be uploaded (${CONFIG_WAIT_SECONDS}/${CONFIG_WAIT_TIMEOUT}s)..."
    sleep 2
    CONFIG_WAIT_SECONDS=$((CONFIG_WAIT_SECONDS + 2))
done

######################## Execute workload ########################
# Run DBMSBenchmarker.
# -f / -r  config and result folder (one subfolder per connection)
# -cs -sf  create subfolder per DBMS connection
# -ms      max number of connection subfolders
# -c       name of the DBMS connection to benchmark
# -ca      alias for the DBMS connection
# -cf      per-connection config file
# -rcp     force parameter recreation (otherwise all streams share the same parameters)
# -sid     stream ID for parallel execution
# -ssh     shuffle query order based on stream ID
# -fixdb   override the database name
# -fixs    override the schema name
# -rw      seconds to wait for the DBMS after a broken connection, then reconnect (0: no reconnect)
# -d / -vq / -vr / -vp / -vs  verbose output flags (verbose mode only)
# -db      debug mode flag (dev mode only)
# -ve      run and print configured EXPLAIN statements after each query (opt-in)
# -se      run configured EXPLAIN statements after the first run of each query and store the result in the protocol (opt-in, independent of -ve)
# -sl      sleep seconds before benchmarking (disabled: handled by BEXHOMA_TIME_START)
# -st      start time for operating (disabled: handled by shell sleep above)
if test $DBMSBENCHMARKER_VERBOSE -gt 0
then
    python -u ./benchmark.py run -b -w connection \
        -f /results/$DBMSBENCHMARKER_CODE \
        -r /results/$DBMSBENCHMARKER_CODE \
        -cs -sf $DBMSBENCHMARKER_CONNECTION \
        -ms $DBMSBENCHMARKER_CLIENT \
        -c "$DBMSBENCHMARKER_CONNECTION" \
        -ca "$DBMSBENCHMARKER_ALIAS" \
        -cf ${DBMSBENCHMARKER_CONNECTION}.config \
        -rcp $DBMSBENCHMARKER_RECREATE_PARAMETER \
        -d \
        -vq \
        -vr \
        -vp \
        -vs \
        -sid $BEXHOMA_CHILD \
        -ssh $DBMSBENCHMARKER_SHUFFLE_QUERIES \
        $( (( DBMSBENCHMARKER_DEV == 1 )) && printf %s '-db' ) \
        $( (( DBMSBENCHMARKER_VERBOSE_EXPLAIN == 1 )) && printf %s '-ve' ) \
        $( (( DBMSBENCHMARKER_STORE_EXPLAIN == 1 )) && printf %s '-se' ) \
        -fixdb "${BEXHOMA_DATABASE:-""}" \
        -fixs "${BEXHOMA_SCHEMA:-""}" \
        -rw "$DBMSBENCHMARKER_RECONNECT_WAIT" \
        | tee /tmp/dbmsbenchmarker.log
    TOOL_EXIT=${PIPESTATUS[0]}
else
    python -u ./benchmark.py run -b -w connection \
        -f /results/$DBMSBENCHMARKER_CODE \
        -r /results/$DBMSBENCHMARKER_CODE \
        -cs -sf $DBMSBENCHMARKER_CONNECTION \
        -ms $DBMSBENCHMARKER_CLIENT \
        -c "$DBMSBENCHMARKER_CONNECTION" \
        -ca "$DBMSBENCHMARKER_ALIAS" \
        -cf ${DBMSBENCHMARKER_CONNECTION}.config \
        -rcp $DBMSBENCHMARKER_RECREATE_PARAMETER \
        -sid $BEXHOMA_CHILD \
        -ssh $DBMSBENCHMARKER_SHUFFLE_QUERIES \
        $( (( DBMSBENCHMARKER_DEV == 1 )) && printf %s '-db' ) \
        $( (( DBMSBENCHMARKER_VERBOSE_EXPLAIN == 1 )) && printf %s '-ve' ) \
        $( (( DBMSBENCHMARKER_STORE_EXPLAIN == 1 )) && printf %s '-se' ) \
        -fixdb "${BEXHOMA_DATABASE:-""}" \
        -fixs "${BEXHOMA_SCHEMA:-""}" \
        -rw "$DBMSBENCHMARKER_RECONNECT_WAIT" \
        | tee /tmp/dbmsbenchmarker.log
    TOOL_EXIT=${PIPESTATUS[0]}
fi

######################## End time measurement ########################
SECONDS_END=$SECONDS
echo "End $SECONDS_END seconds"

DURATION=$((SECONDS_END-SECONDS_START))
echo "Duration $DURATION seconds"

######################## Extract precise benchmark duration from DBMSBenchmarker log ########################
# Default end time is wall-clock now; refine using the duration reported by DBMSBenchmarker.
bexhoma_end_epoch_computed=$(date -u +%s)
DBMSBenchmarker_duration_seconds=$(sed -n 's/DBMSBenchmarker duration.*: //p' /tmp/dbmsbenchmarker.log)
# Strip the trailing " [s]" unit suffix
DBMSBenchmarker_duration=${DBMSBenchmarker_duration_seconds::-4}
bexhoma_end_epoch_computed=$((bexhoma_start_epoch+DBMSBenchmarker_duration))
echo "Computed end at $bexhoma_end_epoch_computed epoch seconds"
echo "because of DBMSBenchmarker_duration:$DBMSBenchmarker_duration"

######################## Show timing information ########################
echo "Benchmarking done"

DATEANDTIME=$(date '+%d.%m.%Y %H:%M:%S');
echo "$DATEANDTIME"

SECONDS_END_SCRIPT=$SECONDS
DURATION_SCRIPT=$((SECONDS_END_SCRIPT-SECONDS_START_SCRIPT))
echo "Duration script $DURATION_SCRIPT seconds"
echo "BEXHOMA_DURATION:$DURATION_SCRIPT"

bexhoma_end_epoch=$(date -u +%s)
echo "End at $bexhoma_start_epoch epoch seconds"
echo "BEXHOMA_START:$bexhoma_start_epoch"
echo "BEXHOMA_END:$bexhoma_end_epoch_computed"

######################## Parameters summary ########################
echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
echo "BEXHOMA_EXPERIMENT:$BEXHOMA_EXPERIMENT"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"
echo "BEXHOMA_TENANT_ID:$BEXHOMA_TENANT_ID"
echo "BEXHOMA_DATABASE:$BEXHOMA_DATABASE"
echo "BEXHOMA_SCHEMA:$BEXHOMA_SCHEMA"
echo "BEXHOMA_CHILD_TENANT:$BEXHOMA_CHILD_TENANT"
echo "BEXHOMA_NUM_PODS_TENANT:$BEXHOMA_NUM_PODS_TENANT"
echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
echo "SF:$SF"
echo "DBMSBENCHMARKER_SHUFFLE_QUERIES:$DBMSBENCHMARKER_SHUFFLE_QUERIES"
echo "DBMSBENCHMARKER_RECREATE_PARAMETER:$DBMSBENCHMARKER_RECREATE_PARAMETER"

######################## Exit ########################
# A failed tool fails the test "Benchmarker pods without errors" through this line, not through
# the exit code: Kubernetes would start a pod that finds no child number in the queue any more,
# and stop the other pods of the job while they still measure.
echo "BEXHOMA_TOOL_EXIT:dbmsbenchmarker:$TOOL_EXIT"
exit 0
