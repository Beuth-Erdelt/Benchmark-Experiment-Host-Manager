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
echo "HARDWARE_TYPE:$HARDWARE_TYPE"
echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
echo "BEXHOMA_EXPERIMENT:$BEXHOMA_EXPERIMENT"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"
BEXHOMA_CHILD_INITIAL="$BEXHOMA_CHILD"
echo "BEXHOMA_CHILD_INITIAL:$BEXHOMA_CHILD_INITIAL"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
echo "HARDWARE_THREADS:$HARDWARE_THREADS"
echo "HARDWARE_TEST_DIR:$HARDWARE_TEST_DIR"
echo "HARDWARE_SIZE:$HARDWARE_SIZE"
echo "BEXHOMA_HOST:$BEXHOMA_HOST"
echo "BEXHOMA_SUT_USER:$BEXHOMA_SUT_USER"
echo "BEXHOMA_SUT_KEY:$BEXHOMA_SUT_KEY"
echo "BEXHOMA_TENANT_BY:$BEXHOMA_TENANT_BY"
echo "BEXHOMA_TENANT_NUM:$BEXHOMA_TENANT_NUM"
echo "BEXHOMA_TENANT_ID:$BEXHOMA_TENANT_ID"

######################## Install the SSH key of the SUT ########################
# bexhoma mounts the SSH key pair of the SUT (bexhoma/ssh.py) at /etc/bexhoma-ssh;
# ssh refuses a key file that others can read, so it is copied with mode 600.
SSH_SECRET_DIR="${BEXHOMA_SSH_SECRET_DIR:-/etc/bexhoma-ssh}"
if [ -s "$SSH_SECRET_DIR/id_ed25519" ]; then
    mkdir -p "$(dirname "$BEXHOMA_SUT_KEY")"
    install -m 600 "$SSH_SECRET_DIR/id_ed25519" "$BEXHOMA_SUT_KEY"
    echo "installed the SSH key of the SUT from $SSH_SECRET_DIR"
else
    echo "no SSH key in $SSH_SECRET_DIR: fio and sysbench cannot reach the SUT"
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

######################## Start measurement of time ########################
SECONDS_START=$SECONDS
echo "Start $SECONDS_START seconds"
bexhoma_start_epoch=$(date -u +%s)

######################## Run hardware benchmark ########################
if [ "$HARDWARE_TYPE" = "sysbench" ]; then
    run_sysbench.sh
elif [ "$HARDWARE_TYPE" = "fio" ]; then
    run_fio.sh
elif [ "$HARDWARE_TYPE" = "sockperf" ]; then
    run_sockperf.sh
elif [ "$HARDWARE_TYPE" = "netperf" ]; then
    run_netperf.sh
elif [ "$HARDWARE_TYPE" = "s3" ]; then
    run_s3.sh
else
    echo "Unknown HARDWARE_TYPE: $HARDWARE_TYPE"
    exit 1
fi
TOOL_EXIT=$?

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
echo "HARDWARE_TYPE:$HARDWARE_TYPE"
echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
echo "BEXHOMA_EXPERIMENT:$BEXHOMA_EXPERIMENT"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"
echo "BEXHOMA_CHILD_INITIAL:$BEXHOMA_CHILD_INITIAL"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
echo "HARDWARE_THREADS:$HARDWARE_THREADS"
echo "HARDWARE_TEST_DIR:$HARDWARE_TEST_DIR"
echo "HARDWARE_SIZE:$HARDWARE_SIZE"
echo "BEXHOMA_HOST:$BEXHOMA_HOST"
echo "BEXHOMA_SUT_USER:$BEXHOMA_SUT_USER"
echo "BEXHOMA_SUT_KEY:$BEXHOMA_SUT_KEY"
echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
echo "BEXHOMA_TENANT_BY:$BEXHOMA_TENANT_BY"
echo "BEXHOMA_TENANT_NUM:$BEXHOMA_TENANT_NUM"
echo "BEXHOMA_TENANT_ID:$BEXHOMA_TENANT_ID"

######################## Exit ########################
# A failed tool fails the test "Benchmarker pods without errors" through this line, not through
# the exit code: Kubernetes would start a pod that finds no child number in the queue any more,
# and stop the other pods of the job while they still measure.
echo "BEXHOMA_TOOL_EXIT:$HARDWARE_TYPE:$TOOL_EXIT"
exit 0
