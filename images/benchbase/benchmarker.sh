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
BEXHOMA_DATABASE_INITIAL="$BEXHOMA_DATABASE"
echo "BEXHOMA_DATABASE_INITIAL:$BEXHOMA_DATABASE_INITIAL"
BEXHOMA_SCHEMA_INITIAL="$BEXHOMA_SCHEMA"
echo "BEXHOMA_SCHEMA_INITIAL:$BEXHOMA_SCHEMA_INITIAL"
echo "BEXHOMA_VOLUME:$BEXHOMA_VOLUME"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"
echo "BEXHOMA_DBMS:$BEXHOMA_DBMS"
echo "BEXHOMA_TENANT_NUM:$BEXHOMA_TENANT_NUM"
echo "BEXHOMA_TENANT_BY:$BEXHOMA_TENANT_BY"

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

######################## Get number of client in job queue ########################
echo "Querying message queue bexhoma-benchmarker-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT"
# redis-cli -h 'bexhoma-messagequeue' lpop "bexhoma-benchmarker-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT"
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

######################## Multi-Tenant parameters ########################
BEXHOMA_NUM_PODS_TMP=$BEXHOMA_NUM_PODS
if [ "$BEXHOMA_TENANT_BY" = "schema" ]; then
    echo "BEXHOMA_TENANT_BY is schema"
    BEXHOMA_NUM_PODS=1
    BEXHOMA_SCHEMA="tenant_$((BEXHOMA_CHILD - 1))"
    BEXHOMA_TENANT_ID=$((BEXHOMA_CHILD - 1))
    echo "BEXHOMA_SCHEMA:$BEXHOMA_SCHEMA"
    echo "BEXHOMA_TENANT_ID:$BEXHOMA_TENANT_ID"
elif [ "$BEXHOMA_TENANT_BY" = "database" ]; then
    echo "BEXHOMA_TENANT_BY is database"
    BEXHOMA_NUM_PODS=1
    BEXHOMA_DATABASE="tenant_$((BEXHOMA_CHILD - 1))"
    BEXHOMA_TENANT_ID=$((BEXHOMA_CHILD - 1))
    echo "BEXHOMA_TENANT_ID:$BEXHOMA_TENANT_ID"
else
    echo "BEXHOMA_TENANT_BY is not set"
    echo "BEXHOMA_TENANT_ID:$BEXHOMA_TENANT_ID"
fi
######################## Multi-Tenant parameters ########################
BEXHOMA_NUM_PODS=$BEXHOMA_NUM_PODS_TMP

######################## JDBC driver that is not part of the image ########################
# BEXHOMA_JAR_URL (from the parameters of the DBMS in cluster.config): the driver is
# downloaded at the start, for drivers whose license does not allow bexhoma to ship them
# in its public images (IBM Db2). BEXHOMA_JAR_SHA256 is checked if set.
if [ -n "$BEXHOMA_JAR_URL" ]
then
    JAR_TARGET="/benchbase/profiles/$BENCHBASE_PROFILE/lib/$(basename "$BEXHOMA_JAR_URL")"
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

######################## Patch parameters ########################
if [ "$BENCHBASE_TERMINALS" = "0" ]; then
    BENCHBASE_TERMINALS="unlimited"
fi
# Benchbase rejects rate 0, so 0 means unlimited target
if [ "$BENCHBASE_TARGET" = "0" ]; then
    BENCHBASE_TARGET="unlimited"
fi
BENCHBASE_WARMUP="${BENCHBASE_WARMUP:-0}"

######################## Show more parameters ########################
echo "SF:$SF"
echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
echo "BENCHBASE_BENCH:$BENCHBASE_BENCH"
echo "BENCHBASE_PROFILE:$BENCHBASE_PROFILE"
echo "BENCHBASE_TARGET:$BENCHBASE_TARGET"
echo "BENCHBASE_TIME:$BENCHBASE_TIME"
echo "BENCHBASE_WARMUP:$BENCHBASE_WARMUP"
echo "BENCHBASE_TERMINALS:$BENCHBASE_TERMINALS"
echo "BENCHBASE_BATCHSIZE:$BENCHBASE_BATCHSIZE"
echo "BENCHBASE_KEY_AND_THINK:$BENCHBASE_KEY_AND_THINK"
echo "BENCHBASE_NEWCONNPERTXN:$BENCHBASE_NEWCONNPERTXN"
BENCHBASE_YCSB_WEIGHTS_INITIAL="$BENCHBASE_YCSB_WEIGHTS"
echo "BENCHBASE_YCSB_WEIGHTS_INITIAL:$BENCHBASE_YCSB_WEIGHTS_INITIAL"
echo "BENCHBASE_YCSB_WORKLOAD:$BENCHBASE_YCSB_WORKLOAD"


######################## Start measurement of time of execution ########################
SECONDS_START=$SECONDS
echo "Start $SECONDS_START seconds"
bexhoma_start_epoch=$(date -u +%s)

######################## Benchmark Config File ###################
case "$BENCHBASE_BENCH" in
    tpcc|twitter|ycsb|auctionmark|epinions|hyadapt|noop|otmetrics|resourcestresser|seats|sibench|smallbank|tatp|voter|wikipedia)
        FILENAME=/tmp/config/$BENCHBASE_PROFILE/sample_${BENCHBASE_BENCH}_config.xml
        ;;
    chbenchmark)
        FILENAME=/tmp/config/$BENCHBASE_PROFILE/sample_chbenchmark_config.xml
        BENCHBASE_BENCH="tpcc,chbenchmark"
        ;;
    *)
        echo "FATAL: unknown benchmark $BENCHBASE_BENCH"
        exit 1
        ;;
esac

######################## Show workload file ###################
echo "FILENAME:$FILENAME"

######################## Remove schema parameter from PGBouncer URL ###################
if [[ "$BEXHOMA_DBMS" == "PGBouncer" ]]; then
    sed -i 's/&amp;currentSchema=BEXHOMA_SCHEMA//g' "$FILENAME"
fi

######################## Replace parameters in workload file ###################
if [[ "$BENCHBASE_BENCH" == "ycsb" && "$BENCHBASE_YCSB_WORKLOAD" == "a" ]]; then
    BENCHBASE_YCSB_WEIGHTS=50,0,0,50,0,0
elif [[ "$BENCHBASE_BENCH" == "ycsb" && "$BENCHBASE_YCSB_WORKLOAD" == "b" ]]; then
    BENCHBASE_YCSB_WEIGHTS=95,0,0,5,0,0
elif [[ "$BENCHBASE_BENCH" == "ycsb" && "$BENCHBASE_YCSB_WORKLOAD" == "c" ]]; then
    BENCHBASE_YCSB_WEIGHTS=100,0,0,0,0,0
elif [[ "$BENCHBASE_BENCH" == "ycsb" && "$BENCHBASE_YCSB_WORKLOAD" == "d" ]]; then
    BENCHBASE_YCSB_WEIGHTS=95,5,0,0,0,0
elif [[ "$BENCHBASE_BENCH" == "ycsb" && "$BENCHBASE_YCSB_WORKLOAD" == "e" ]]; then
    BENCHBASE_YCSB_WEIGHTS=0,5,95,0,0,0
elif [[ "$BENCHBASE_BENCH" == "ycsb" && "$BENCHBASE_YCSB_WORKLOAD" == "f" ]]; then
    BENCHBASE_YCSB_WEIGHTS=50,0,0,0,0,50
fi

# Benchbase counts the rows of YCSB in thousands, bexhoma in millions as for the YCSB tool: SF 1 = 1,000,000 rows
BENCHBASE_SCALEFACTOR=$SF
if [[ "$BENCHBASE_BENCH" == "ycsb" ]]; then
    BENCHBASE_SCALEFACTOR=$((SF * 1000))
fi

sed -i "s/BEXHOMA_HOST/$BEXHOMA_HOST/" $FILENAME
sed -i "s/BEXHOMA_PORT/$BEXHOMA_PORT/" $FILENAME
sed -i "s/BEXHOMA_USER/$BEXHOMA_USER/" $FILENAME
sed -i "s/BEXHOMA_PASSWORD/$BEXHOMA_PASSWORD/" $FILENAME
sed -i "s/BEXHOMA_DATABASE/$BEXHOMA_DATABASE/" $FILENAME
sed -i "s/BEXHOMA_SCHEMA/$BEXHOMA_SCHEMA/" $FILENAME
sed -i "s/BENCHBASE_TIME/$BENCHBASE_TIME/" $FILENAME
sed -i "s/BENCHBASE_WARMUP/$BENCHBASE_WARMUP/" $FILENAME
sed -i "s/BENCHBASE_TARGET/$BENCHBASE_TARGET/" $FILENAME
sed -i "s/BEXHOMA_SF/$BENCHBASE_SCALEFACTOR/" $FILENAME
sed -i "s/BENCHBASE_BATCHSIZE/$BENCHBASE_BATCHSIZE/" $FILENAME
sed -i "s/BENCHBASE_TERMINALS/$BENCHBASE_TERMINALS/" $FILENAME
# 0 keeps BenchBase's default loaderThreads (one per processor): drop the element
if [ "${BENCHBASE_LOADER_THREADS:-0}" = "0" ]; then
    sed -i "\|<loaderThreads>BENCHBASE_LOADER_THREADS</loaderThreads>|d" $FILENAME
else
    sed -i "s/BENCHBASE_LOADER_THREADS/$BENCHBASE_LOADER_THREADS/" $FILENAME
fi
sed -i "s/BENCHBASE_ISOLATION/$BENCHBASE_ISOLATION/" $FILENAME
sed -i "s/BENCHBASE_NEWCONNPERTXN/$BENCHBASE_NEWCONNPERTXN/" $FILENAME
sed -i "s/BENCHBASE_YCSB_WEIGHTS/$BENCHBASE_YCSB_WEIGHTS/" $FILENAME

if [ "$BENCHBASE_KEY_AND_THINK" = "true" ]; then
    sed -i 's/<!--<preExecutionWait>/<preExecutionWait>/g' $FILENAME
    sed -i 's/preExecutionWait>-->/preExecutionWait>/g' $FILENAME
    sed -i 's/<!--<postExecutionWait>/<postExecutionWait>/g' $FILENAME
    sed -i 's/postExecutionWait>-->/postExecutionWait>/g' $FILENAME
fi

cat $FILENAME

ls -lh

pwd

######################## Execute workload ###################
# The output of time goes to stdout, so it cannot land inside the ####BEXHOMA#### block of the merged pod log
if echo "$BENCHBASE_STATUS_INTERVAL" | grep -qE '^[0-9]+$'; then
    echo "Benchbase dump status"
    { time sh ./entrypoint.sh run --bench $BENCHBASE_BENCH -c $FILENAME --create=false --load=false --execute=true --interval-monitor $BENCHBASE_STATUS_INTERVAL ; } 2>&1
else
    { time sh ./entrypoint.sh run --bench $BENCHBASE_BENCH -c $FILENAME --create=false --load=false --execute=true ; } 2>&1
fi
TOOL_EXIT=$?




######################## End time measurement ###################
SECONDS_END=$SECONDS
echo "End $SECONDS_END seconds"

DURATION=$((SECONDS_END-SECONDS_START))
echo "Duration $DURATION seconds"

######################## Show result files ###################
ls -lh /benchbase/results
# cat /benchbase/results/*

######################## Show result summary ###################
echo "####BEXHOMA####"
cat /benchbase/results/*.summary.json
echo "####BEXHOMA####"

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
echo "BEXHOMA_DATABASE_INITIAL:$BEXHOMA_DATABASE_INITIAL"
echo "BEXHOMA_SCHEMA_INITIAL:$BEXHOMA_SCHEMA_INITIAL"
echo "BEXHOMA_VOLUME:$BEXHOMA_VOLUME"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"
echo "BEXHOMA_DBMS:$BEXHOMA_DBMS"
echo "BEXHOMA_TENANT_NUM:$BEXHOMA_TENANT_NUM"
echo "BEXHOMA_TENANT_BY:$BEXHOMA_TENANT_BY"
echo "SF:$SF"
echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
echo "BENCHBASE_BENCH:$BENCHBASE_BENCH"
echo "BENCHBASE_PROFILE:$BENCHBASE_PROFILE"
echo "BENCHBASE_TARGET:$BENCHBASE_TARGET"
echo "BENCHBASE_TIME:$BENCHBASE_TIME"
echo "BENCHBASE_TERMINALS:$BENCHBASE_TERMINALS"
echo "BENCHBASE_BATCHSIZE:$BENCHBASE_BATCHSIZE"
echo "BENCHBASE_KEY_AND_THINK:$BENCHBASE_KEY_AND_THINK"
echo "BENCHBASE_NEWCONNPERTXN:$BENCHBASE_NEWCONNPERTXN"
echo "BENCHBASE_YCSB_WEIGHTS_INITIAL:$BENCHBASE_YCSB_WEIGHTS_INITIAL"
echo "BENCHBASE_YCSB_WORKLOAD:$BENCHBASE_YCSB_WORKLOAD"
echo "BEXHOMA_TENANT_ID:$BEXHOMA_TENANT_ID"
echo "FILENAME:$FILENAME"

######################## Latency histograms ###################
# Benchbase writes one line per measured transaction to *.raw.csv (name and latency in microseconds).
# They are counted per transaction type and printed as JSON between markers. The buckets are those of
# HdrHistogram with 3 significant digits: exact below 2048, then 1024 buckets per doubling, each named
# by its largest value. This comes after BEXHOMA_END, so it is not part of the measured time.
# Without the file (Benchbase failed before its results) nothing is printed.
print_benchbase_histograms() {
    if ! ls /benchbase/results/*.raw.csv >/dev/null 2>&1; then
        return
    fi
    echo "####BEXHOMA-HISTOGRAM####"
    awk -F, '
        FNR > 1 {
            width = 1
            while ($4 >= 2048 * width) width *= 2
            count[$2 "," sprintf("%.0f", (int($4 / width) + 1) * width - 1)]++
        }
        END { for (key in count) printf "%s,%.0f\n", key, count[key] }' /benchbase/results/*.raw.csv \
    | sort -t, -k1,1 -k2,2n \
    | awk -F, '
        function print_operation() {
            if (operation != "")
                printf "{\"tool\": \"benchbase\", \"operation\": \"%s\", \"unit\": \"us\", \"count\": %.0f, \"buckets\": {%s}}\n", operation, count, buckets
        }
        {
            if ($1 != operation) {
                print_operation()
                operation = $1; count = 0; buckets = ""
            }
            buckets = buckets (buckets == "" ? "" : ", ") "\"" $2 "\": " $3
            count += $3
        }
        END { print_operation() }'
    echo "####BEXHOMA-HISTOGRAM####"
}
print_benchbase_histograms

######################## Exit ########################
# A failed tool fails the test "Benchmarker pods without errors" through this line, not through
# the exit code: Kubernetes would start a pod that finds no child number in the queue any more,
# and stop the other pods of the job while they still measure.
echo "BEXHOMA_TOOL_EXIT:benchbase:$TOOL_EXIT"
exit 0
