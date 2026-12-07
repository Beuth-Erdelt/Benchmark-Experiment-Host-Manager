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
# Authors: Patrick K. Erdelt
# Copyright (C) 2026 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.

######################## Start timing ########################
DATEANDTIME=$(date '+%d.%m.%Y %H:%M:%S');
echo "NOW: $DATEANDTIME"
SECONDS_START_SCRIPT=$SECONDS
bexhoma_start_epoch=$(date -u +%s)

######################## Show general parameters ########################
echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
echo "BEXHOMA_EXPERIMENT:$BEXHOMA_EXPERIMENT"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"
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
	base_raw=/bexhoma-data/clickbench/tsv
else
	base_raw=/tmp/clickbench/tsv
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
	redis-cli -h 'bexhoma-messagequeue' decr "bexhoma-generator-podcount-job-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT-$BEXHOMA_DATA_JOB"
	while : ; do
		PODS_MISSING="$(redis-cli -h 'bexhoma-messagequeue' get bexhoma-generator-podcount-job-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT-$BEXHOMA_DATA_JOB)"
		echo "Pods still missing in job: $PODS_MISSING"
		if [[ "$PODS_MISSING" =~ ^-?[0-9]+$ ]] && test "$PODS_MISSING" -le 0
		then
			echo "OK, all pods in job are ready."
			break
		else
			sleep 1
		fi
	done
fi

######################## Helpers ###################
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
		sleep 5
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
	time wget --no-verbose --tries=5 --retry-connrefused --waitretry=10 --timeout=120 -O $staging/hits.tsv.gz "$CLICKBENCH_URL"
	if [ $? -ne 0 ]; then
		echo "FATAL: download of $CLICKBENCH_URL failed"
		rm -rf $staging
		return 1
	fi
	echo "Downloaded in $((SECONDS-SECONDS_START_DOWNLOAD)) seconds"
	ls -l $staging/hits.tsv.gz
	(cd $staging && time sha256sum hits.tsv.gz > hits.tsv.gz.sha256)
	local sum
	sum=$(cut -d' ' -f1 $staging/hits.tsv.gz.sha256)
	echo "SHA-256 of the download: $sum"
	if [ -n "$CLICKBENCH_SHA256" ] && [ "$sum" != "$CLICKBENCH_SHA256" ]; then
		echo "FATAL: SHA-256 $sum differs from the pinned CLICKBENCH_SHA256 $CLICKBENCH_SHA256"
		rm -rf $staging
		return 1
	fi
	echo "$CLICKBENCH_URL" > $staging/hits.tsv.gz.url
	# the markers go first, so a reader never sees a new file with an old marker
	rm -f $base_raw/.complete $base_raw/hits.tsv.gz.verified
	mv -f $staging/hits.tsv.gz $staging/hits.tsv.gz.sha256 $staging/hits.tsv.gz.url $base_raw/ || { echo "FATAL: moving the download failed"; return 1; }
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
	stat -c '%s %Y' $base_raw/hits.tsv.gz
}

write_verified() {
	# write_verified <sha256>: record a successful full check; written aside and renamed,
	# as pods of other experiments may read it at the same time
	local tmp=$base_raw/.verified-${HOSTNAME:-$$}
	echo "$1 $(file_state) $(date -u '+%Y-%m-%dT%H:%M:%SZ')" > $tmp && mv -f $tmp $base_raw/hits.tsv.gz.verified
}

verify_download() {
	# a reused download must match the checksum stored next to it (and the pinned one);
	# hashing is skipped while the record of the last full check names the same
	# checksum, size and mtime
	local sum
	sum=$(cut -d' ' -f1 $base_raw/hits.tsv.gz.sha256)
	local verified=""
	if [ -f $base_raw/hits.tsv.gz.verified ]; then
		verified=$(cat $base_raw/hits.tsv.gz.verified)
	fi
	if [ "${CLICKBENCH_VERIFY:-marker}" != "full" ] && [ -n "$verified" ] \
		&& [ "$(echo "$verified" | cut -d' ' -f1-3)" == "$sum $(file_state)" ]
	then
		echo "Verify $base_raw/hits.tsv.gz: unchanged since the full check at $(echo "$verified" | cut -d' ' -f4) (size $(echo "$verified" | cut -d' ' -f2), mtime $(echo "$verified" | cut -d' ' -f3)); no hashing"
	else
		echo "Verify $base_raw/hits.tsv.gz against hits.tsv.gz.sha256"
		(cd $base_raw && time sha256sum --check --status hits.tsv.gz.sha256)
		if [ $? -ne 0 ]; then
			rm -f $base_raw/hits.tsv.gz.verified
			echo "FATAL: $base_raw/hits.tsv.gz does not match $base_raw/hits.tsv.gz.sha256; delete the folder or download again (-xrd)"
			return 1
		fi
		write_verified "$sum"
	fi
	if [ -n "$CLICKBENCH_SHA256" ] && [ "$sum" != "$CLICKBENCH_SHA256" ]; then
		echo "FATAL: stored SHA-256 $sum differs from the pinned CLICKBENCH_SHA256 $CLICKBENCH_SHA256"
		return 1
	fi
	if [ "$(cat $base_raw/hits.tsv.gz.url)" != "$CLICKBENCH_URL" ]; then
		echo "FATAL: $base_raw/hits.tsv.gz came from $(cat $base_raw/hits.tsv.gz.url), not from $CLICKBENCH_URL; download again (-xrd)"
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

######################## Execute ###################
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
	with_lock $rows_folder unpack || finish 1
else
	echo "Pod $BEXHOMA_CHILD: waiting for pod 1 to provide $rows_folder"
	waited=0
	while [ ! -f "$rows_folder/.complete" ]; do
		sleep 5
		waited=$((waited+5))
		if test $((waited % 60)) -eq 0; then echo "Waiting for $rows_folder/.complete ($waited s)"; fi
		if test $waited -gt ${CLICKBENCH_WAIT_TIMEOUT:-21600}; then
			echo "FATAL: waited $waited seconds for $rows_folder/.complete"
			finish 1
		fi
	done
fi

######################## Provenance ###################
echo "CLICKBENCH_SOURCE_URL:$(cat $base_raw/hits.tsv.gz.url 2> /dev/null)"
echo "CLICKBENCH_SOURCE_SHA256:$(cut -d' ' -f1 $base_raw/hits.tsv.gz.sha256 2> /dev/null)"
echo "CLICKBENCH_FILE:$rows_folder/hits.tsv"
echo "CLICKBENCH_FILE_ROWS:$(cat $rows_folder/hits.tsv.rows 2> /dev/null)"
echo "Duration $((SECONDS-SECONDS_START)) seconds"
echo "Generating done"
finish 0
