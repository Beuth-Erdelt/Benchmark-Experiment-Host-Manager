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
echo "BEXHOMA_DBMS:$BEXHOMA_DBMS"
echo "BEXHOMA_DBMS_TYPE:$BEXHOMA_DBMS_TYPE"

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

######################## Adjust parameter to job number ########################
if [ -z "$YCSB_ROWS" ]
then
    YCSB_ROWS=$((SF*100000))
fi

if [ -z "$YCSB_OPERATIONS" ]
then
    YCSB_OPERATIONS=$((SF*100000))
fi

######################## Generate workflow ########################
# for parallel benchmarking pods
OPERATIONS_TOTAL=$(($YCSB_OPERATIONS*$BEXHOMA_NUM_PODS))
# for loading phase
ROW_PART=$(($YCSB_ROWS/$BEXHOMA_NUM_PODS))
ROW_START=$(($YCSB_ROWS/$BEXHOMA_NUM_PODS*($BEXHOMA_CHILD-1)))
# for benchmarking phase - workload D and E, we again insert 5% new rows
ROWS_TO_INSERT=$(awk "BEGIN {print 0.05*$OPERATIONS_TOTAL}")
ROW_PART_AFTER_LOADING=$(($ROWS_TO_INSERT/$BEXHOMA_NUM_PODS))
# The number of inserts of a pod is random (5% of the operations, binomially distributed), so a
# pod may insert more than ROW_PART_AFTER_LOADING keys. The key ranges of neighbouring pods are
# therefore spaced 25% wider than that, otherwise a pod running over its range collides with
# the keys of the next pod (duplicate key errors).
ROW_STRIDE_AFTER_LOADING=$(($ROW_PART_AFTER_LOADING+$ROW_PART_AFTER_LOADING/4+100))
ROW_START_AFTER_LOADING=$(($ROW_STRIDE_AFTER_LOADING*($BEXHOMA_CHILD-1)+$YCSB_ROWS))
# if new rows are to be inserted in benchmark, too
ROWS_AFTER_BENCHMARK=$((ROW_START_AFTER_LOADING+ROW_PART_AFTER_LOADING))

# benchmarking uses the complete key range so all parallel pods cover the full dataset
ROW_PART=$YCSB_ROWS
ROW_START=0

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

######################## Show more parameters ########################
echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
echo "SF:$SF"
echo "YCSB_ROWS:$YCSB_ROWS"
echo "ROW_PART:$ROW_PART"
echo "ROW_START:$ROW_START"
echo "ROWS_TO_INSERT:$ROWS_TO_INSERT"
echo "ROWS_AFTER_BENCHMARK:$ROWS_AFTER_BENCHMARK"
echo "ROW_PART_AFTER_LOADING:$ROW_PART_AFTER_LOADING"
echo "ROW_START_AFTER_LOADING:$ROW_START_AFTER_LOADING"
echo "OPERATIONS_TOTAL:$OPERATIONS_TOTAL"
echo "YCSB_OPERATIONS:$YCSB_OPERATIONS"
echo "YCSB_THREADCOUNT:$YCSB_THREADCOUNT"
echo "YCSB_TARGET:$YCSB_TARGET"
echo "YCSB_WORKLOAD:$YCSB_WORKLOAD"
echo "YCSB_BATCHSIZE:$YCSB_BATCHSIZE"
echo "YCSB_MEASUREMENT_TYPE:$YCSB_MEASUREMENT_TYPE"
echo "YCSB_INSERTORDER:$YCSB_INSERTORDER"
echo "YCSB_MAX_EXECUTION:$YCSB_MAX_EXECUTION"

######################## Generate driver file ########################
# Redis, Cassandra, Aerospike, MongoDB or JDBC
#redis.cluster=false  # Set to true if using Redis Cluster
#redis.pipeline=true  # Enable pipelining for performance
#redis.pipeline.maxsize=50  # Adjust based on workload
if [[ "$YCSB_USE_HOSTLIST" == "1" || "$YCSB_USE_HOSTLIST" == "true" ]]; then
    echo "YCSB_USE_HOSTLIST is enabled"
    URL=$BEXHOMA_URL_LIST
else
    echo "YCSB_USE_HOSTLIST is not enabled"
    URL=$BEXHOMA_URL
fi

if [[ "$BEXHOMA_DBMS_TYPE" == "redis" || "$BEXHOMA_DBMS_TYPE" == "redis-cluster" ]]; then
    echo "BEXHOMA_DBMS_TYPE is set to Redis"
    echo "redis.host=$BEXHOMA_HOST
redis.port=$BEXHOMA_PORT
redis.passwd=$BEXHOMA_PASSWORD
" > db.properties
elif [[ "$BEXHOMA_DBMS_TYPE" == "cassandra" ]]; then
    echo "BEXHOMA_DBMS_TYPE is set to Cassandra"
    # The driver connects to every node it discovers on the port of its contact points,
    # so a cluster is reached through its workers on 9042, not through the SUT service.
    if [ -n "$BEXHOMA_WORKER_LIST" ]; then
        echo "hosts=$BEXHOMA_WORKER_LIST
port=9042
" > db.properties
    else
        echo "hosts=$BEXHOMA_HOST
port=$BEXHOMA_PORT
" > db.properties
    fi
elif [[ "$BEXHOMA_DBMS_TYPE" == "aerospike" ]]; then
    echo "BEXHOMA_DBMS_TYPE is set to Aerospike"
    # The client learns all nodes of a cluster from the seed and connects to each of them.
    echo "as.host=$BEXHOMA_HOST
as.port=$BEXHOMA_PORT
as.namespace=${AEROSPIKE_NAMESPACE:-ycsb}
" > db.properties
elif [[ "$BEXHOMA_DBMS_TYPE" == "mongodb" ]]; then
    echo "BEXHOMA_DBMS_TYPE is set to MongoDB"
    # The members of a replica set are the workers. The driver connects to them under the names
    # in the configuration of the set, so these must be the names in BEXHOMA_WORKER_LIST.
    if [ -n "$BEXHOMA_WORKER_LIST" ]; then
        MONGODB_HOSTS="${BEXHOMA_WORKER_LIST//,/:27017,}:27017"
    else
        MONGODB_HOSTS="$BEXHOMA_HOST:$BEXHOMA_PORT"
    fi
    # All threads share one client: one connection per thread, the default is at most 100.
    MONGODB_OPTIONS="w=${MONGODB_WRITE_CONCERN:-majority}&readPreference=${MONGODB_READ_PREFERENCE:-primary}&maxPoolSize=$YCSB_THREADCOUNT"
    if [ -n "$MONGODB_REPLICASET" ]; then
        MONGODB_OPTIONS="replicaSet=$MONGODB_REPLICASET&$MONGODB_OPTIONS"
    fi
    echo "mongodb.url=mongodb://$MONGODB_HOSTS/${MONGODB_DATABASE:-ycsb}?$MONGODB_OPTIONS
" > db.properties
else
    echo "db.driver=$BEXHOMA_DRIVER
db.url=$URL
db.user=$BEXHOMA_USER
db.passwd=$BEXHOMA_PASSWORD
" > db.properties
fi

if [ -z "$YCSB_BATCHSIZE" ]
then
    echo "YCSB_BATCHSIZE is empty"
else
    echo "YCSB_BATCHSIZE is NOT empty"
    echo "db.batchsize=$YCSB_BATCHSIZE" >> db.properties
    echo "jdbc.batchupdateapi=true" >> db.properties
fi

cat db.properties

######################## Generate workflow file ########################
FILENAME_TEMPLATE="workloads/workload$YCSB_WORKLOAD"
FILENAME=/tmp/workload
cp $FILENAME_TEMPLATE $FILENAME
echo "FILENAME:$FILENAME"
echo "FILENAME_TEMPLATE:$FILENAME_TEMPLATE"

sed -i "s/ROWS_AFTER_BENCHMARK/$ROWS_AFTER_BENCHMARK/" $FILENAME
sed -i "s/ROW_START_AFTER_LOADING/$ROW_START_AFTER_LOADING/" $FILENAME
sed -i "s/ROW_PART_AFTER_LOADING/$ROW_PART_AFTER_LOADING/" $FILENAME
sed -i "s/YCSB_ROWS/$YCSB_ROWS/" $FILENAME
sed -i "s/OPERATIONS_TOTAL/$OPERATIONS_TOTAL/" $FILENAME
sed -i "s/YCSB_OPERATIONS/$YCSB_OPERATIONS/" $FILENAME
sed -i "s/ROW_START/$ROW_START/" $FILENAME
sed -i "s/ROW_PART/$ROW_PART/" $FILENAME
sed -i "s/YCSB_THREADCOUNT/$YCSB_THREADCOUNT/" $FILENAME
sed -i "s/YCSB_TARGET/$YCSB_TARGET/" $FILENAME
sed -i "s/YCSB_STATUS_INTERVAL/$YCSB_STATUS_INTERVAL/" $FILENAME
sed -i "s/YCSB_MEASUREMENT_TYPE/$YCSB_MEASUREMENT_TYPE/" $FILENAME
sed -i "s/YCSB_INSERTORDER/$YCSB_INSERTORDER/" $FILENAME

cat $FILENAME

######################## Start measurement of time ########################
SECONDS_START=$SECONDS
echo "Start $SECONDS_START seconds"
bexhoma_start_epoch=$(date -u +%s)

######################## Build optional flags ###################
if [ "${YCSB_MAX_EXECUTION:-0}" -gt 0 ]; then
    YCSB_MAXEXECTIME_FLAG="-p maxexecutiontime=$YCSB_MAX_EXECUTION"
else
    YCSB_MAXEXECTIME_FLAG=""
fi

######################## Latency histograms ###################
# YCSB writes its results to a file, with one line per histogram bucket ([READ], 250, 2.0).
# Bucket lines go to the log as JSON between markers, all other lines as YCSB prints them.
# Without the file (YCSB failed before its results) nothing is printed.
YCSB_EXPORT_FILE=/tmp/ycsb_export.txt
YCSB_EXPORT_FLAGS=""
if [ "$YCSB_MEASUREMENT_TYPE" == "hdrhistogram" ]; then
    YCSB_EXPORT_FLAGS="-p measurement.histogram.verbose=true -p exportfile=$YCSB_EXPORT_FILE"
fi

print_ycsb_export() {
    if [ ! -f "$YCSB_EXPORT_FILE" ]; then
        return
    fi
    grep -vE '^\[[^]]+\], [0-9]+, ' "$YCSB_EXPORT_FILE"
    echo "####BEXHOMA-HISTOGRAM####"
    awk -F', ' '
        function print_operation() {
            if (operation != "")
                printf "{\"tool\": \"ycsb\", \"operation\": \"%s\", \"unit\": \"us\", \"count\": %.0f, \"buckets\": {%s}}\n", operation, count, buckets
        }
        /^\[[^]]+\], [0-9]+, / {
            name = substr($1, 2, length($1) - 2)
            if (name != operation) {
                print_operation()
                operation = name; count = 0; buckets = ""
            }
            buckets = buckets (buckets == "" ? "" : ", ") "\"" $2 "\": " sprintf("%.0f", $3)
            count += $3
        }
        END { print_operation() }' "$YCSB_EXPORT_FILE"
    echo "####BEXHOMA-HISTOGRAM####"
}

######################## Execute workload ###################
# YCSB ends with 0 even if no thread could connect; the output is kept to find threads that gave up
{
# to force "new" method of measurement: -p measurementtype=hdrhistogram
if [[ "$BEXHOMA_DBMS_TYPE" == "redis" ]]; then
    if test $YCSB_STATUS -ne 0
    then
        # report status
        time bin/ycsb run redis -P $FILENAME -P db.properties -cp jars/$BEXHOMA_JAR $YCSB_MAXEXECTIME_FLAG $YCSB_EXPORT_FLAGS -s
    else
        time bin/ycsb run redis -P $FILENAME -P db.properties -cp jars/$BEXHOMA_JAR $YCSB_MAXEXECTIME_FLAG $YCSB_EXPORT_FLAGS
    fi
elif [[ "$BEXHOMA_DBMS_TYPE" == "redis-cluster" ]]; then
    if test $YCSB_STATUS -ne 0
    then
        # report status
        time bin/ycsb run redis -P $FILENAME -P db.properties -cp jars/$BEXHOMA_JAR -p redis.cluster=true $YCSB_MAXEXECTIME_FLAG $YCSB_EXPORT_FLAGS -s
    else
        time bin/ycsb run redis -P $FILENAME -P db.properties -cp jars/$BEXHOMA_JAR -p redis.cluster=true $YCSB_MAXEXECTIME_FLAG $YCSB_EXPORT_FLAGS
    fi
elif [[ "$BEXHOMA_DBMS_TYPE" == "cassandra" ]]; then
    if test $YCSB_STATUS -ne 0
    then
        # report status
        time bin/ycsb run cassandra-cql -P $FILENAME -P db.properties -cp jars/$BEXHOMA_JAR $YCSB_MAXEXECTIME_FLAG $YCSB_EXPORT_FLAGS -s
    else
        time bin/ycsb run cassandra-cql -P $FILENAME -P db.properties -cp jars/$BEXHOMA_JAR $YCSB_MAXEXECTIME_FLAG $YCSB_EXPORT_FLAGS
    fi
elif [[ "$BEXHOMA_DBMS_TYPE" == "aerospike" ]]; then
    if test $YCSB_STATUS -ne 0
    then
        # report status
        time bin/ycsb run aerospike -P $FILENAME -P db.properties $YCSB_MAXEXECTIME_FLAG $YCSB_EXPORT_FLAGS -s
    else
        time bin/ycsb run aerospike -P $FILENAME -P db.properties $YCSB_MAXEXECTIME_FLAG $YCSB_EXPORT_FLAGS
    fi
elif [[ "$BEXHOMA_DBMS_TYPE" == "mongodb" ]]; then
    if test $YCSB_STATUS -ne 0
    then
        # report status
        time bin/ycsb run mongodb -P $FILENAME -P db.properties $YCSB_MAXEXECTIME_FLAG $YCSB_EXPORT_FLAGS -s
    else
        time bin/ycsb run mongodb -P $FILENAME -P db.properties $YCSB_MAXEXECTIME_FLAG $YCSB_EXPORT_FLAGS
    fi
else
    if test $YCSB_STATUS -ne 0
    then
        # report status
        time bin/ycsb run jdbc -P $FILENAME -P db.properties -cp jars/$BEXHOMA_JAR $YCSB_MAXEXECTIME_FLAG $YCSB_EXPORT_FLAGS -s
    else
        time bin/ycsb run jdbc -P $FILENAME -P db.properties -cp jars/$BEXHOMA_JAR $YCSB_MAXEXECTIME_FLAG $YCSB_EXPORT_FLAGS
    fi
fi
} 2>&1 | tee /tmp/ycsb.log
TOOL_EXIT=${PIPESTATUS[0]}
THREADS_FAILED=$(grep -c '^site\.ycsb\.DBException' /tmp/ycsb.log)
if [ "$TOOL_EXIT" -eq 0 ] && [ "$THREADS_FAILED" -gt 0 ]; then
    echo "FATAL: $THREADS_FAILED YCSB threads ended without work"
    TOOL_EXIT=1
fi

print_ycsb_export

######################## End time measurement ###################
SECONDS_END=$SECONDS
echo "End $SECONDS_END seconds"

DURATION=$((SECONDS_END-SECONDS_START))
echo "Duration $DURATION seconds"

######################## Show timing information ###################
echo "Benchmarking done"

DATEANDTIME=$(date '+%d.%m.%Y %H:%M:%S');
echo "$DATEANDTIME"

SECONDS_END_SCRIPT=$SECONDS
DURATION_SCRIPT=$((SECONDS_END_SCRIPT-SECONDS_START_SCRIPT))
echo "Duration $DURATION_SCRIPT seconds"
echo "BEXHOMA_DURATION:$DURATION_SCRIPT"

bexhoma_end_epoch=$(date -u +%s)
echo "BEXHOMA_START:$bexhoma_start_epoch"
echo "BEXHOMA_END:$bexhoma_end_epoch"

######################## Parameters summary ########################
echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
echo "BEXHOMA_EXPERIMENT:$BEXHOMA_EXPERIMENT"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"
echo "BEXHOMA_DBMS:$BEXHOMA_DBMS"
echo "BEXHOMA_DBMS_TYPE:$BEXHOMA_DBMS_TYPE"
echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
echo "SF:$SF"
echo "YCSB_ROWS:$YCSB_ROWS"
echo "ROW_PART:$ROW_PART"
echo "ROW_START:$ROW_START"
echo "ROWS_TO_INSERT:$ROWS_TO_INSERT"
echo "ROWS_AFTER_BENCHMARK:$ROWS_AFTER_BENCHMARK"
echo "ROW_PART_AFTER_LOADING:$ROW_PART_AFTER_LOADING"
echo "ROW_START_AFTER_LOADING:$ROW_START_AFTER_LOADING"
echo "OPERATIONS_TOTAL:$OPERATIONS_TOTAL"
echo "YCSB_OPERATIONS:$YCSB_OPERATIONS"
echo "YCSB_THREADCOUNT:$YCSB_THREADCOUNT"
echo "YCSB_TARGET:$YCSB_TARGET"
echo "YCSB_WORKLOAD:$YCSB_WORKLOAD"
echo "YCSB_BATCHSIZE:$YCSB_BATCHSIZE"
echo "YCSB_MEASUREMENT_TYPE:$YCSB_MEASUREMENT_TYPE"
echo "YCSB_INSERTORDER:$YCSB_INSERTORDER"
echo "YCSB_MAX_EXECUTION:$YCSB_MAX_EXECUTION"
echo "FILENAME:$FILENAME"
echo "FILENAME_TEMPLATE:$FILENAME_TEMPLATE"

######################## Exit ########################
# A failed tool fails the test "Benchmarker pods without errors" through this line, not through
# the exit code: Kubernetes would start a pod that finds no child number in the queue any more,
# and stop the other pods of the job while they still measure.
echo "BEXHOMA_TOOL_EXIT:ycsb:$TOOL_EXIT"
exit 0
