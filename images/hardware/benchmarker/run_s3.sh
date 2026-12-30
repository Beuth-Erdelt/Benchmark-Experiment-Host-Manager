#!/bin/bash
# S3 benchmark (HARDWARE_TYPE=s3): elbencho runs in this pod against the bucket of the SUT.
# One round writes objects, reads them back, asks for their attributes, lists and deletes them.

######################## Show parameters ########################
echo "HARDWARE_S3_SIZE:$HARDWARE_S3_SIZE"
echo "HARDWARE_S3_PARTSIZE:$HARDWARE_S3_PARTSIZE"
echo "HARDWARE_S3_OBJECTS:$HARDWARE_S3_OBJECTS"
echo "HARDWARE_THREADS:$HARDWARE_THREADS"
echo "BEXHOMA_S3_ENDPOINT:$BEXHOMA_S3_ENDPOINT"
echo "BEXHOMA_S3_REGION:$BEXHOMA_S3_REGION"
echo "BEXHOMA_S3_BUCKET:$BEXHOMA_S3_BUCKET"
echo "BEXHOMA_S3_PREFIX:$BEXHOMA_S3_PREFIX"
echo "BEXHOMA_S3_PATH_STYLE:$BEXHOMA_S3_PATH_STYLE"

UUID=$(cat /proc/sys/kernel/random/uuid)
RESULT_JSON="/results/$BEXHOMA_EXPERIMENT/s3.$BEXHOMA_CONNECTION.$BEXHOMA_CLIENT.$UUID.json"
RESULT_CSV="/results/$BEXHOMA_EXPERIMENT/s3.$BEXHOMA_CONNECTION.$BEXHOMA_CLIENT.$UUID.csv"
: > "$RESULT_JSON"

######################## Build elbencho argument list ########################
# A prefix per pod and round: parallel pods share one bucket, and LIST and DELETE must only
# see the objects of this pod.
S3_PREFIX="$BEXHOMA_S3_PREFIX/hardware/pod-${BEXHOMA_CHILD}-${UUID}/"
S3_TOTAL=$((HARDWARE_THREADS * HARDWARE_S3_OBJECTS))
# elbencho reads the keys from these variables: they are in no command line and no output
export AWS_ACCESS_KEY_ID="$BEXHOMA_S3_ACCESS_KEY"
export AWS_SECRET_ACCESS_KEY="$BEXHOMA_S3_SECRET_KEY"
export AWS_EC2_METADATA_DISABLED=true
ELBENCHO_ARGS=(--s3endpoints "$BEXHOMA_S3_ENDPOINT" --s3region "$BEXHOMA_S3_REGION" --s3objprefix "$S3_PREFIX"
               -t "$HARDWARE_THREADS" -n 1 -N "$HARDWARE_S3_OBJECTS" -s "$HARDWARE_S3_SIZE" -b "$HARDWARE_S3_PARTSIZE"
               --lat --latpercent --lathisto --nolive --jsonfile "$RESULT_JSON")
if [ "$BEXHOMA_S3_PATH_STYLE" = "false" ]; then
    ELBENCHO_ARGS+=(--s3virtaddr)
fi

S3_VALID=1
if [ -z "$BEXHOMA_S3_ENDPOINT" ] || [ -z "$BEXHOMA_S3_PREFIX" ] || [ -z "$AWS_ACCESS_KEY_ID" ]; then
    echo "ERROR: this pod got no bucket (BEXHOMA_S3_* is not set)"
    S3_VALID=0
elif [ "$BEXHOMA_S3_TLS_VERIFY" = "false" ] && [[ "$BEXHOMA_S3_ENDPOINT" == https://* ]]; then
    echo "ERROR: elbencho cannot skip the verification of certificates (tls_verify: False)"
    S3_VALID=0
fi

######################## Run elbencho, one phase after the other ########################
run_phase() {
    local name="$1"
    shift
    echo "=== elbencho: $name size=$HARDWARE_S3_SIZE partsize=$HARDWARE_S3_PARTSIZE threads=$HARDWARE_THREADS objects=$S3_TOTAL ==="
    elbencho "${ELBENCHO_ARGS[@]}" "$@" "$BEXHOMA_S3_BUCKET" 2>&1
    local exit_code=$?
    echo "=== elbencho exit code: $exit_code ==="
    return $exit_code
}

if [ "$S3_VALID" = "1" ]; then
    # a phase works on the objects of the PUT phase, so the first failure ends the round
    run_phase PUT --write \
        && run_phase GET --read \
        && run_phase HEAD --stat \
        && run_phase LIST --s3listobj "$S3_TOTAL" \
        || S3_VALID=0
    # also after a failure, so that no objects are left behind
    if [ "$S3_VALID" = "1" ]; then
        run_phase DELETE --delfiles || S3_VALID=0
    else
        run_phase DELETE --delfiles --nodelerr
        echo "ERROR: a phase of elbencho failed, see above; this round has no results"
    fi
fi

######################## Transform result for evaluation ########################
# The results of the slowest thread's end (last_done) count: all objects of the phase.
# Rates are computed from count and time, because elbencho rounds them to integers.
value() {
    local phase="$1" expression="$2"
    if [ "$S3_VALID" != "1" ]; then
        echo 0
        return
    fi
    jq -rs --arg phase "$phase" \
        "[.[] | select(.phase_type == \$phase) | .last_done] | last | ($expression) // 0" "$RESULT_JSON" 2>/dev/null || echo 0
}

declare -A PHASES=([PUT]=WRITE [GET]=READ [HEAD]=HEADOBJ [LIST]=LISTOBJ [DELETE]=RMOBJECTS)
HEADER="size,partsize,objects_per_thread,threads"
ROW="$HARDWARE_S3_SIZE,$HARDWARE_S3_PARTSIZE,$HARDWARE_S3_OBJECTS,$HARDWARE_THREADS"
report() {
    echo "HARDWARE_S3_$1:$2"
    HEADER="$HEADER,$(echo "$1" | tr '[:upper:]' '[:lower:]')"
    ROW="$ROW,$2"
}
SECONDS_OF_PHASE='([(.elapsed_time_ms | tonumber), 1] | max / 1000)'
for operation in PUT GET HEAD LIST DELETE; do
    phase="${PHASES[$operation]}"
    report "${operation}_OBJECTS_PER_SEC" "$(value "$phase" "(.entries | tonumber) / $SECONDS_OF_PHASE")"
    if [ "$operation" = "PUT" ] || [ "$operation" = "GET" ]; then
        report "${operation}_THROUGHPUT_MIBPS" "$(value "$phase" "(.bytes | tonumber) / 1048576 / $SECONDS_OF_PHASE")"
    fi
    report "${operation}_LAT_AVG_MS" "$(value "$phase" '.latency.entries.avg_us | tonumber / 1000')"
    report "${operation}_LAT_P50_MS" "$(value "$phase" '.latency.entries.percentiles_us["50"] | tonumber / 1000')"
    report "${operation}_LAT_P99_MS" "$(value "$phase" '.latency.entries.percentiles_us["99"] | tonumber / 1000')"
done

######################## Write CSV summary ########################
echo "$HEADER" > "$RESULT_CSV"
echo "$ROW" >> "$RESULT_CSV"
echo "$RESULT_JSON"
echo "$RESULT_CSV"
cat "$RESULT_CSV"

######################## Latency histograms ########################
# The buckets elbencho computes the percentiles above from, named by their upper bound in
# microseconds. The evaluator adds them over the pods to compute percentiles of all requests.
# Nothing is printed for a round without results.
if [ "$S3_VALID" = "1" ]; then
    echo "####BEXHOMA-HISTOGRAM####"
    for operation in PUT GET HEAD LIST DELETE; do
        jq -cs --arg phase "${PHASES[$operation]}" --arg operation "$operation" '
            [.[] | select(.phase_type == $phase) | .last_done] | last
            | .latency.entries.histogram.buckets // [] | select(length > 0)
            | {tool: "elbencho", operation: $operation, unit: "us", count: (map(.count | tonumber) | add),
               buckets: (map({(.range | capture("-(?<upper>[0-9]+)us$").upper): (.count | tonumber)}) | add)}' "$RESULT_JSON"
    done
    echo "####BEXHOMA-HISTOGRAM####"
fi

######################## Exit code ########################
[ "$S3_VALID" = "1" ]
