#!/bin/bash
# Generator of ClickBench: downloads hits.tsv.gz once to the shared data volume and
# unpacks it (all rows, or the first CLICKBENCH_ROWS rows). Data is downloaded, not
# generated; the name "generator" is the role of this initContainer in bexhoma.
#
# Layout on the data volume (STORE_RAW_DATA=1, /bexhoma-data):
#   /bexhoma-data/clickbench/tsv/hits.tsv.gz          the download
#   /bexhoma-data/clickbench/tsv/hits.tsv.gz.sha256   its SHA-256 (sha256sum format)
#   /bexhoma-data/clickbench/tsv/hits.tsv.gz.url      the URL it came from
#   /bexhoma-data/clickbench/tsv/hits.tsv.gz.verified "<sha256> <size> <mtime> <time of check>" of the
#                                             last full check; while size and mtime are unchanged,
#                                             a reuse skips hashing (CLICKBENCH_VERIFY=full: always hash)
#   /bexhoma-data/clickbench/tsv/.complete            marker: download complete and checked
#   /bexhoma-data/clickbench/tsv/<all|rows-N>/hits.tsv       unpacked, as the loaders read it
#   /bexhoma-data/clickbench/tsv/<all|rows-N>/hits.tsv.rows  its number of rows
#   /bexhoma-data/clickbench/tsv/<all|rows-N>/.complete      marker: unpacked
#
# Pod 1 of a loading job downloads and unpacks; the other pods of the job wait for
# the unpacked folder. Configurations that load at the same time share the files:
# a Redis lock lets one pod work, the others wait for its marker. Files are written
# to a staging folder and moved in (atomic rename), the marker comes last, so a
# killed pod leaves no half file.
#
# CLICKBENCH_FORMAT=parquet provides the data as one Parquet file instead (-xsrc parquet,
# parquet-s3), with the same layout and rules below /bexhoma-data/clickbench/parquet/:
#   hits.parquet, .sha256, .url, .verified, .complete        the download
#   <all|rows-N>/hits.parquet, .rows, .sha256, .complete     the file the DBMS reads: the
#                                             download itself (hard link), or its first N
#                                             rows, written by DuckDB
#
# Authors: Patrick K. Erdelt
# Copyright (C) 2026 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.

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
echo "BEXHOMA_EXPERIMENT:$BEXHOMA_EXPERIMENT"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"
CLICKBENCH_FORMAT="${CLICKBENCH_FORMAT:-tsv}"
case "$CLICKBENCH_FORMAT" in
	tsv)
		download_file=hits.tsv.gz
		data_file=hits.tsv
		;;
	parquet)
		download_file=hits.parquet
		data_file=hits.parquet
		CLICKBENCH_URL=$CLICKBENCH_PARQUET_URL
		CLICKBENCH_SHA256=$CLICKBENCH_PARQUET_SHA256
		;;
	*)
		echo "FATAL: unknown CLICKBENCH_FORMAT $CLICKBENCH_FORMAT (tsv or parquet)"
		exit 1
		;;
esac
echo "CLICKBENCH_FORMAT:$CLICKBENCH_FORMAT"
echo "CLICKBENCH_URL:$CLICKBENCH_URL"
echo "CLICKBENCH_ROWS:$CLICKBENCH_ROWS"
echo "CLICKBENCH_SHA256 (pinned):$CLICKBENCH_SHA256"
echo "CLICKBENCH_VERIFY:$CLICKBENCH_VERIFY"

######################## Data-job suffix for parallel-loading-job keys ########################
# Always set by Python, even for a single loader entry — no conditional needed.
BEXHOMA_DATA_JOB="${BEXHOMA_DATA_JOB:-1}"

######################## Get number of client in job queue ########################
echo "Querying message queue bexhoma-loading-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT-$BEXHOMA_EXPERIMENT_RUN-$BEXHOMA_DATA_JOB"
BEXHOMA_CHILD="$(redis-cli -h 'bexhoma-messagequeue' lpop bexhoma-loading-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT-$BEXHOMA_EXPERIMENT_RUN-$BEXHOMA_DATA_JOB)"
if [ -z "$BEXHOMA_CHILD" ]
then
	echo "FATAL: no child index available from message queue bexhoma-loading-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT-$BEXHOMA_EXPERIMENT_RUN-$BEXHOMA_DATA_JOB (queue empty or Redis unreachable)"
	exit 1
fi
echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
mkdir -p /tmp/clickbench
echo "$BEXHOMA_CHILD" > /tmp/clickbench/BEXHOMA_CHILD

######################## Destination of raw data ########################
if test $STORE_RAW_DATA -gt 0
then
	base_raw=/bexhoma-data/clickbench/$CLICKBENCH_FORMAT
else
	base_raw=/tmp/clickbench/$CLICKBENCH_FORMAT
fi
if test "${CLICKBENCH_ROWS:-0}" -gt 0
then
	rows_folder=$base_raw/rows-$CLICKBENCH_ROWS
else
	rows_folder=$base_raw/all
fi
mkdir -p $base_raw $rows_folder
echo "base_raw:$base_raw"
echo "destination_raw:$rows_folder"

######################## Wait until all pods of job are ready ########################
if test $BEXHOMA_SYNCH_GENERATE -gt 0
then
	echo "Decrementing job counter bexhoma-generator-podcount-job-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT-$BEXHOMA_DATA_JOB"
	bexhoma_wait_for_pods "bexhoma-generator-podcount-job-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT-$BEXHOMA_DATA_JOB" "job"
fi

######################## Start timing, after all pods of the job are there ########################
bexhoma_start_epoch=$(date -u +%s)

######################## Helpers ###################
not_working() {
	# not_working <epoch>: since then, this pod has waited for another one, which is not
	# generating; the start moves by it, so that end - start is the time this pod worked
	bexhoma_start_epoch=$((bexhoma_start_epoch+$(date -u +%s)-$1))
}
finish() {
	# finish <exit code>: timing lines and exit
	bexhoma_end_epoch=$(date -u +%s)
	DURATION_SCRIPT=$((SECONDS-SECONDS_START_SCRIPT))
	echo "Duration $DURATION_SCRIPT seconds (script total)"
	echo "BEXHOMA_DURATION:$DURATION_SCRIPT"
	echo "BEXHOMA_START:$bexhoma_start_epoch"
	echo "BEXHOMA_END:$bexhoma_end_epoch"
	exit $1
}
LOCK_TTL=120
lock_key() {
	echo "bexhoma-clickbench-lock-$(echo "$1" | tr '/' '_')"
}
with_lock() {
	# with_lock <folder> <function>: run <function> unless <folder>/.complete exists,
	# by one pod at a time across all experiments; the others wait for the marker
	local folder=$1 work=$2 key
	key=$(lock_key "$folder")
	local waited=0
	while : ; do
		if [ -f "$folder/.complete" ] && test $STORE_RAW_DATA_RECREATE -eq 0
		then
			echo "Found $folder/.complete"
			return 0
		fi
		if [ "$(redis-cli -h 'bexhoma-messagequeue' set "$key" "$HOSTNAME" NX EX $LOCK_TTL)" == "OK" ]
		then
			echo "Got lock $key"
			# keep the lock alive while working; it expires LOCK_TTL seconds after a killed pod
			( while sleep 30; do redis-cli -h 'bexhoma-messagequeue' expire "$key" $LOCK_TTL > /dev/null; done ) &
			local keeper=$!
			$work
			local rc=$?
			kill $keeper 2> /dev/null
			redis-cli -h 'bexhoma-messagequeue' del "$key" > /dev/null
			if [ $rc -ne 0 ]; then
				return $rc
			fi
			# with recreate, do it once per pod, not again in the next loop
			STORE_RAW_DATA_RECREATE=0
			return 0
		fi
		if test $((waited % 60)) -eq 0; then
			echo "Waiting for $folder (lock $key held by $(redis-cli -h 'bexhoma-messagequeue' get "$key"))"
		fi
		local waiting_since
		waiting_since=$(date -u +%s)
		sleep 5
		not_working $waiting_since
		waited=$((waited+5))
		if test $waited -gt ${CLICKBENCH_WAIT_TIMEOUT:-21600}; then
			echo "FATAL: waited $waited seconds for $folder"
			return 1
		fi
	done
}

######################## Download ###################
download() {
	local staging=$base_raw/.staging-${HOSTNAME:-$$}
	rm -rf $staging
	mkdir -p $staging
	echo "Download $CLICKBENCH_URL"
	SECONDS_START_DOWNLOAD=$SECONDS
	time wget --no-verbose --tries=5 --retry-connrefused --waitretry=10 --timeout=120 -O $staging/$download_file "$CLICKBENCH_URL"
	if [ $? -ne 0 ]; then
		echo "FATAL: download of $CLICKBENCH_URL failed"
		rm -rf $staging
		return 1
	fi
	echo "Downloaded in $((SECONDS-SECONDS_START_DOWNLOAD)) seconds"
	ls -l $staging/$download_file
	(cd $staging && time sha256sum $download_file > $download_file.sha256)
	local sum
	sum=$(cut -d' ' -f1 $staging/$download_file.sha256)
	echo "SHA-256 of the download: $sum"
	if [ -n "$CLICKBENCH_SHA256" ] && [ "$sum" != "$CLICKBENCH_SHA256" ]; then
		echo "FATAL: SHA-256 $sum differs from the pinned CLICKBENCH_SHA256 $CLICKBENCH_SHA256"
		rm -rf $staging
		return 1
	fi
	echo "$CLICKBENCH_URL" > $staging/$download_file.url
	# the markers go first, so a reader never sees a new file with an old marker
	rm -f $base_raw/.complete $base_raw/$download_file.verified
	mv -f $staging/$download_file $staging/$download_file.sha256 $staging/$download_file.url $base_raw/ || { echo "FATAL: moving the download failed"; return 1; }
	# the file was just hashed: record that check (mv keeps size and mtime)
	write_verified "$sum"
	touch $base_raw/.complete
	rm -rf $staging
	# the unpacked folders came from the old download
	DOWNLOADED=1
	return 0
}

file_state() {
	# size in bytes and mtime (epoch seconds) of the download
	stat -c '%s %Y' $base_raw/$download_file
}

write_verified() {
	# write_verified <sha256>: record a successful full check; written aside and renamed,
	# as pods of other experiments may read it at the same time
	local tmp=$base_raw/.verified-${HOSTNAME:-$$}
	echo "$1 $(file_state) $(date -u '+%Y-%m-%dT%H:%M:%SZ')" > $tmp && mv -f $tmp $base_raw/$download_file.verified
}

verify_download() {
	# a reused download must match the checksum stored next to it (and the pinned one);
	# hashing is skipped while the record of the last full check names the same
	# checksum, size and mtime
	local sum
	sum=$(cut -d' ' -f1 $base_raw/$download_file.sha256)
	local verified=""
	if [ -f $base_raw/$download_file.verified ]; then
		verified=$(cat $base_raw/$download_file.verified)
	fi
	if [ "${CLICKBENCH_VERIFY:-marker}" != "full" ] && [ -n "$verified" ] \
		&& [ "$(echo "$verified" | cut -d' ' -f1-3)" == "$sum $(file_state)" ]
	then
		echo "Verify $base_raw/$download_file: unchanged since the full check at $(echo "$verified" | cut -d' ' -f4) (size $(echo "$verified" | cut -d' ' -f2), mtime $(echo "$verified" | cut -d' ' -f3)); no hashing"
	else
		echo "Verify $base_raw/$download_file against $download_file.sha256"
		(cd $base_raw && time sha256sum --check --status $download_file.sha256)
		if [ $? -ne 0 ]; then
			rm -f $base_raw/$download_file.verified
			echo "FATAL: $base_raw/$download_file does not match $base_raw/$download_file.sha256; delete the folder or download again (-xrd)"
			return 1
		fi
		write_verified "$sum"
	fi
	if [ -n "$CLICKBENCH_SHA256" ] && [ "$sum" != "$CLICKBENCH_SHA256" ]; then
		echo "FATAL: stored SHA-256 $sum differs from the pinned CLICKBENCH_SHA256 $CLICKBENCH_SHA256"
		return 1
	fi
	if [ "$(cat $base_raw/$download_file.url)" != "$CLICKBENCH_URL" ]; then
		echo "FATAL: $base_raw/$download_file came from $(cat $base_raw/$download_file.url), not from $CLICKBENCH_URL; download again (-xrd)"
		return 1
	fi
	echo "Download verified"
	return 0
}

######################## Unpack ###################
unpack() {
	local staging=$rows_folder/.staging-${HOSTNAME:-$$}
	rm -rf $staging
	mkdir -p $staging
	SECONDS_START_UNPACK=$SECONDS
	if test "${CLICKBENCH_ROWS:-0}" -gt 0
	then
		echo "Unpack the first $CLICKBENCH_ROWS rows to $rows_folder"
		# head closes the pipe early; pigz then fails with a broken pipe, which is expected
		pigz -dc $base_raw/hits.tsv.gz | head -n $CLICKBENCH_ROWS > $staging/hits.tsv
	else
		echo "Unpack all rows to $rows_folder"
		time pigz -dc $base_raw/hits.tsv.gz > $staging/hits.tsv
		if [ $? -ne 0 ]; then
			echo "FATAL: unpacking failed"
			rm -rf $staging
			return 1
		fi
	fi
	local rows
	rows=$(wc -l < $staging/hits.tsv)
	echo "Unpacked $rows rows in $((SECONDS-SECONDS_START_UNPACK)) seconds"
	if test "${CLICKBENCH_ROWS:-0}" -gt 0 && test $rows -ne $CLICKBENCH_ROWS; then
		echo "FATAL: $rows rows, expected $CLICKBENCH_ROWS"
		rm -rf $staging
		return 1
	fi
	if test "${CLICKBENCH_ROWS:-0}" -eq 0 && [ -n "$CLICKBENCH_EXPECTED_ROWS" ] && test $rows -ne $CLICKBENCH_EXPECTED_ROWS; then
		echo "FATAL: $rows rows, expected $CLICKBENCH_EXPECTED_ROWS"
		rm -rf $staging
		return 1
	fi
	echo "$rows" > $staging/hits.tsv.rows
	rm -f $rows_folder/.complete
	mv -f $staging/hits.tsv $staging/hits.tsv.rows $rows_folder/ || { echo "FATAL: moving the unpacked file failed"; return 1; }
	touch $rows_folder/.complete
	rm -rf $staging
	ls -l $rows_folder
	return 0
}

######################## Parquet: whole file or its first rows ###################
run_duckdb() {
	# run_duckdb <sql>: values only, one row per line; stops at the first error
	duckdb -bail -noheader -list -c "$1"
}

provide_parquet() {
	local staging=$rows_folder/.staging-${HOSTNAME:-$$}
	local source=$base_raw/$download_file
	rm -rf $staging
	mkdir -p $staging
	SECONDS_START_CUT=$SECONDS
	local expected rows
	if test "${CLICKBENCH_ROWS:-0}" -gt 0
	then
		expected=$CLICKBENCH_ROWS
		echo "Write the first $CLICKBENCH_ROWS rows of $source to $rows_folder ($(duckdb --version))"
		# rows keep the order of the source; codec and row groups are close to the ones of the source
		time run_duckdb "SET memory_limit='$CLICKBENCH_DUCKDB_MEMORY'; SET threads=$CLICKBENCH_DUCKDB_THREADS; SET temp_directory='$staging/tmp'; SET preserve_insertion_order=true; COPY (SELECT * FROM read_parquet('$source') LIMIT $CLICKBENCH_ROWS) TO '$staging/$data_file' (FORMAT parquet, COMPRESSION snappy, ROW_GROUP_SIZE $CLICKBENCH_ROW_GROUP_SIZE);"
		if [ $? -ne 0 ]; then
			echo "FATAL: writing the first $CLICKBENCH_ROWS rows failed"
			rm -rf $staging
			return 1
		fi
		rm -rf $staging/tmp
		(cd $staging && sha256sum $data_file > $data_file.sha256)
	else
		expected=$CLICKBENCH_EXPECTED_ROWS
		echo "Provide all rows in $rows_folder"
		# the same file under a second name; a copy only where the volume has no hard links
		ln $source $staging/$data_file 2> /dev/null || cp $source $staging/$data_file || { echo "FATAL: providing $source failed"; rm -rf $staging; return 1; }
		cp $source.sha256 $staging/$data_file.sha256
	fi
	rows=$(run_duckdb "SELECT num_rows FROM parquet_file_metadata('$staging/$data_file');")
	echo "Provided $rows rows in $((SECONDS-SECONDS_START_CUT)) seconds"
	if ! [[ "$rows" =~ ^[0-9]+$ ]] || { [ -n "$expected" ] && test "$rows" -ne "$expected"; }; then
		echo "FATAL: $rows rows, expected $expected"
		rm -rf $staging
		return 1
	fi
	echo "$rows" > $staging/$data_file.rows
	# an old file goes first: mv refuses to replace a file by another hard link to it
	rm -f $rows_folder/.complete $rows_folder/$data_file
	mv -f $staging/$data_file $staging/$data_file.rows $staging/$data_file.sha256 $rows_folder/ || { echo "FATAL: moving the file failed"; return 1; }
	touch $rows_folder/.complete
	rm -rf $staging
	ls -l $rows_folder
	return 0
}

######################## Execute ###################
if [ "$CLICKBENCH_FORMAT" == "parquet" ]
then
	provide=provide_parquet
else
	provide=unpack
fi
SECONDS_START=$SECONDS
if test $BEXHOMA_CHILD -eq 1
then
	DOWNLOADED=0
	RECREATE=$STORE_RAW_DATA_RECREATE
	with_lock $base_raw download || finish 1
	if test $DOWNLOADED -eq 0
	then
		verify_download || finish 1
	fi
	# a new download (or -xrd) invalidates the unpacked folder
	if test $DOWNLOADED -gt 0 || test $RECREATE -gt 0
	then
		STORE_RAW_DATA_RECREATE=1
	fi
	with_lock $rows_folder $provide || finish 1
else
	echo "Pod $BEXHOMA_CHILD: waiting for pod 1 to provide $rows_folder"
	waited=0
	waiting_since=$(date -u +%s)
	# short steps: this pod ends the timespan of the job
	while [ ! -f "$rows_folder/.complete" ]; do
		sleep 1
		waited=$((waited+1))
		if test $((waited % 60)) -eq 0; then echo "Waiting for $rows_folder/.complete ($waited s)"; fi
		if test $waited -gt ${CLICKBENCH_WAIT_TIMEOUT:-21600}; then
			echo "FATAL: waited $waited seconds for $rows_folder/.complete"
			finish 1
		fi
	done
	not_working $waiting_since
fi

######################## Provenance ###################
echo "CLICKBENCH_SOURCE_URL:$(cat $base_raw/$download_file.url 2> /dev/null)"
echo "CLICKBENCH_SOURCE_SHA256:$(cut -d' ' -f1 $base_raw/$download_file.sha256 2> /dev/null)"
echo "CLICKBENCH_FILE:$rows_folder/$data_file"
echo "CLICKBENCH_FILE_ROWS:$(cat $rows_folder/$data_file.rows 2> /dev/null)"
if [ -f $rows_folder/$data_file.sha256 ]; then
	echo "CLICKBENCH_FILE_SHA256:$(cut -d' ' -f1 $rows_folder/$data_file.sha256)"
fi
echo "Duration $((SECONDS-SECONDS_START)) seconds"
echo "Generating done"
finish 0
