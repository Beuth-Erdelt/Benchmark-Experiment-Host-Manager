#!/bin/bash
# Loader of ClickBench for DBMS that read the data as Parquet from object storage
# (-xsrc parquet-s3): uploads hits.parquet, as provided by the generator with
# CLICKBENCH_FORMAT=parquet, to the bucket of the SUT (BEXHOMA_S3_*, set by bexhoma).
# One pod uploads the one file in parts (S3 multipart upload), as a single request may
# have 5 GB at most. The keys are passed in the environment only.
#
# Authors: Patrick K. Erdelt
# Copyright (C) 2026 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.

######################## Start timing ########################
DATEANDTIME=$(date '+%d.%m.%Y %H:%M:%S');
echo "NOW: $DATEANDTIME"
SECONDS_START_SCRIPT=$SECONDS

######################## Show general parameters ########################
echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "CLICKBENCH_ROWS:$CLICKBENCH_ROWS"
BEXHOMA_CHILD=$(cat /tmp/clickbench/BEXHOMA_CHILD )
echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
BEXHOMA_DATA_JOB="${BEXHOMA_DATA_JOB:-1}"
echo "BEXHOMA_S3_ENDPOINT:$BEXHOMA_S3_ENDPOINT"
echo "BEXHOMA_S3_REGION:$BEXHOMA_S3_REGION"
echo "BEXHOMA_S3_BUCKET:$BEXHOMA_S3_BUCKET"
echo "BEXHOMA_S3_PREFIX:$BEXHOMA_S3_PREFIX"
echo "BEXHOMA_S3_PATH_STYLE:$BEXHOMA_S3_PATH_STYLE"
echo "BEXHOMA_S3_TLS_VERIFY:$BEXHOMA_S3_TLS_VERIFY"
echo "CLICKBENCH_S3_CHUNK_SIZE:$CLICKBENCH_S3_CHUNK_SIZE"
echo "CLICKBENCH_S3_CONCURRENCY:$CLICKBENCH_S3_CONCURRENCY"
if [ -z "$BEXHOMA_S3_ENDPOINT" ] || [ -z "$BEXHOMA_S3_BUCKET" ] || [ -z "$BEXHOMA_S3_PREFIX" ] || [ -z "$BEXHOMA_S3_ACCESS_KEY" ]; then
    echo "FATAL: this pod got no bucket (BEXHOMA_S3_* is not set)"
    exit 1
fi
if test "$BEXHOMA_NUM_PODS" -ne 1; then
    echo "FATAL: one loading pod uploads the file, not $BEXHOMA_NUM_PODS"
    exit 1
fi

######################## Source file ########################
. /tmp/loader-common.sh
clickbench_source

######################## Destination ########################
# rclone reads these variables; no configuration file, no key on the command line
export RCLONE_CONFIG=""
export RCLONE_S3_PROVIDER=Other
export RCLONE_S3_ENV_AUTH=true
export AWS_ACCESS_KEY_ID="$BEXHOMA_S3_ACCESS_KEY"
export AWS_SECRET_ACCESS_KEY="$BEXHOMA_S3_SECRET_KEY"
export RCLONE_S3_ENDPOINT="$BEXHOMA_S3_ENDPOINT"
export RCLONE_S3_REGION="$BEXHOMA_S3_REGION"
export RCLONE_S3_FORCE_PATH_STYLE="${BEXHOMA_S3_PATH_STYLE:-true}"
# the bucket exists; the keys may not create one
export RCLONE_S3_NO_CHECK_BUCKET=true
if [ "$BEXHOMA_S3_TLS_VERIFY" = "false" ]; then
    export RCLONE_NO_CHECK_CERTIFICATE=true
elif [ -f /etc/bexhoma-s3-ca/ca.crt ]; then
    export RCLONE_CA_CERT=/etc/bexhoma-s3-ca/ca.crt
fi
key="$BEXHOMA_S3_PREFIX/$part_name"
destination=":s3:$BEXHOMA_S3_BUCKET/$key"

######################## Wait until all pods of job and round are ready ########################
clickbench_barriers

######################## Start measurement of time ########################
bexhoma_start_epoch=$(date -u +%s)
SECONDS_START=$SECONDS
echo "Start $SECONDS_START seconds"

######################## Execute loading ###################
source_bytes=$(stat -c %s "$source_file")
echo "============================"
echo "Upload $source_file ($source_bytes bytes, $lines rows) to s3://$BEXHOMA_S3_BUCKET/$key with $(rclone version | head -n 1)"
# always upload, also over an object of the same size; each part carries a checksum of its own,
# the source file was checked by the generator
time rclone copyto --ignore-times --s3-disable-checksum --s3-upload-cutoff "$CLICKBENCH_S3_CHUNK_SIZE" \
    --s3-chunk-size "$CLICKBENCH_S3_CHUNK_SIZE" --s3-upload-concurrency "$CLICKBENCH_S3_CONCURRENCY" \
    --retries 2 --low-level-retries 5 --stats 30s --stats-one-line --stats-log-level NOTICE "$source_file" "$destination"
EXITCODE=$?
object_bytes=""
if test $EXITCODE -eq 0; then
    object_bytes=$(rclone lsf --files-only --format s --low-level-retries 5 "$destination")
fi
FAILED=0
if test $EXITCODE -eq 0 && [ "$object_bytes" == "$source_bytes" ]
then
    echo "Import ok (object has $object_bytes bytes)"
    echo "BEXHOMA_INGEST:$part_name:$lines:$lines:ok"
else
    echo "Import failed (exit code $EXITCODE; expected $source_bytes bytes, object has ${object_bytes:-none})"
    echo "BEXHOMA_INGEST:$part_name:$lines:0:failed"
    FAILED=1
fi

######################## End ###################
clickbench_finish $FAILED
