#!/bin/bash

######################## Show parameters ########################
echo "BEXHOMA_HOST:$BEXHOMA_HOST"
echo "BEXHOMA_SUT_USER:$BEXHOMA_SUT_USER"
echo "BEXHOMA_SUT_KEY:$BEXHOMA_SUT_KEY"
echo "HARDWARE_THREADS:$HARDWARE_THREADS"
echo "HARDWARE_DURATION:$HARDWARE_DURATION"

######################## Set SSH options ########################
# bexhoma-service maps the SUT's real SSH port (22) to service port 9091,
# same as every other DBMS's port-dbms mapping (see deploymenttemplate-Hardware.yml).
SSH_PORT=9091
# LogLevel=ERROR suppresses ssh's "Warning: Permanently added ... to the list of
# known hosts" notice, which would otherwise print on every single call since
# UserKnownHostsFile=/dev/null discards the host key each time; real errors
# (connection failures, etc.) still print at this log level.
SSH_OPTS="-p ${SSH_PORT} -i ${BEXHOMA_SUT_KEY} -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR"

######################## Store raw results ########################
UUID=$(cat /proc/sys/kernel/random/uuid)
RESULT_CPU="/results/$BEXHOMA_EXPERIMENT/sysbench.$BEXHOMA_CONNECTION.$BEXHOMA_CLIENT.$UUID.cpu.txt"
RESULT_MEMORY="/results/$BEXHOMA_EXPERIMENT/sysbench.$BEXHOMA_CONNECTION.$BEXHOMA_CLIENT.$UUID.memory.txt"

######################## Run sysbench CPU benchmark ########################
# --time bounds the run to HARDWARE_DURATION seconds (same knob -xtd already
# uses for fio's --runtime), so a round's actual wall-clock length is
# controllable and long enough for -m/-mc monitoring to sample it; without
# --time, sysbench cpu falls back to its own short built-in default.
echo "=== sysbench CPU ==="
ssh ${SSH_OPTS} "${BEXHOMA_SUT_USER}@${BEXHOMA_HOST}" \
  "sysbench cpu --cpu-max-prime=20000 --threads=${HARDWARE_THREADS} --time=${HARDWARE_DURATION} --histogram run" > "$RESULT_CPU"
CPU_EXIT=$?
cat "$RESULT_CPU"
echo "$RESULT_CPU"

######################## Run sysbench memory benchmark ########################
# --time=HARDWARE_DURATION caps this phase the same way; --memory-total-size
# still applies too, so on very fast memory this phase can finish earlier
# than HARDWARE_DURATION once 10G has been transferred - that's fine, the CPU
# phase above already spends the full HARDWARE_DURATION.
echo "=== sysbench Memory ==="
ssh ${SSH_OPTS} "${BEXHOMA_SUT_USER}@${BEXHOMA_HOST}" \
  "sysbench memory --memory-block-size=1K --memory-total-size=10G --threads=${HARDWARE_THREADS} --time=${HARDWARE_DURATION} run" > "$RESULT_MEMORY"
MEMORY_EXIT=$?
cat "$RESULT_MEMORY"
echo "$RESULT_MEMORY"

######################## Transform result for evaluation ########################
# sysbench has no JSON output mode, so the summary lines are pulled out with sed
# instead of parsed structurally.
cpu_events_per_sec=$(grep -m1 "events per second" "$RESULT_CPU" | sed -n 's/.*events per second: *\([0-9.]*\).*/\1/p')
cpu_total_time_s=$(grep -m1 "total time:" "$RESULT_CPU" | sed -n 's/.*total time: *\([0-9.]*\)s.*/\1/p')
cpu_lat_p95_ms=$(grep -m1 "95th percentile" "$RESULT_CPU" | sed -n 's/.*95th percentile: *\([0-9.]*\).*/\1/p')

memory_ops_per_sec=$(grep -m1 "per second)" "$RESULT_MEMORY" | sed -n 's/.*(\([0-9.]*\) per second).*/\1/p')
memory_throughput_mibps=$(grep -m1 "MiB/sec)" "$RESULT_MEMORY" | sed -n 's/.*(\([0-9.]*\) MiB\/sec).*/\1/p')
memory_lat_p95_ms=$(grep -m1 "95th percentile" "$RESULT_MEMORY" | sed -n 's/.*95th percentile: *\([0-9.]*\).*/\1/p')

######################## Echo KEY:VALUE summary ########################
echo "HARDWARE_SYSBENCH_CPU_EVENTS_PER_SEC:$cpu_events_per_sec"
echo "HARDWARE_SYSBENCH_CPU_TOTAL_TIME_S:$cpu_total_time_s"
echo "HARDWARE_SYSBENCH_CPU_LAT_P95_MS:$cpu_lat_p95_ms"
echo "HARDWARE_SYSBENCH_MEMORY_OPS_PER_SEC:$memory_ops_per_sec"
echo "HARDWARE_SYSBENCH_MEMORY_THROUGHPUT_MIBPS:$memory_throughput_mibps"
echo "HARDWARE_SYSBENCH_MEMORY_LAT_P95_MS:$memory_lat_p95_ms"

######################## Latency histogram ########################
# --histogram prints the buckets the percentile above comes from, in milliseconds. The evaluator
# adds them over the pods to compute percentiles of all events. Only for the CPU test: a memory
# operation takes less than the smallest bucket, 0.001 ms.
# Below 0.03 ms, neighbouring buckets are printed with the same value and are added up here.
cpu_events=$(sed -n 's/.*total number of events: *\([0-9]*\).*/\1/p' "$RESULT_CPU")
if [ -n "$cpu_events" ]; then
    echo "####BEXHOMA-HISTOGRAM####"
    awk -v events="$cpu_events" '
        /^ +[0-9.]+ \|/ { count[$1] += $NF }
        END {
            printf "{\"tool\":\"sysbench\",\"operation\":\"cpu\",\"unit\":\"ms\",\"count\":%s,\"buckets\":{", events
            for (value in count) { printf "%s\"%s\":%d", separator, value, count[value]; separator = "," }
            print "}}"
        }' "$RESULT_CPU"
    echo "####BEXHOMA-HISTOGRAM####"
fi

######################## Exit code ########################
if [ "$CPU_EXIT" -ne 0 ]; then
    exit "$CPU_EXIT"
fi
exit "$MEMORY_EXIT"
