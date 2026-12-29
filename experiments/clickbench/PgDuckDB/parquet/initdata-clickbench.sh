#!/bin/sh
# Benchmark-Experiment-Host-Manager | experiments/clickbench/PgDuckDB/parquet
# Authors: Patrick K. Erdelt
# Copyright (C) 2026 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.
# Purpose: First post-load script of -xsrc parquet, run in the pod of the SUT (sh -e): copies
#          hits.parquet from the shared data volume, where the loading job has put it, to the volume
#          of the SUT and compares the SHA-256. Only this pod has that volume mounted, so no loading
#          pod can write to it. A failure leaves no file, so that no query can read a wrong one.

# CLICKBENCH_ROWS (-xrows, 0 = all rows) is set in this pod for -xsrc parquet only
if [ -z "$CLICKBENCH_ROWS" ]; then
    echo "nothing to copy: the file is in the bucket of the SUT"
    exit 0
fi
source_folder=/bexhoma-data/clickbench/parquet/all
if [ "$CLICKBENCH_ROWS" -gt 0 ]; then
    source_folder=/bexhoma-data/clickbench/parquet/rows-$CLICKBENCH_ROWS
fi
source_file=$source_folder/hits.parquet
# as in initschema-clickbench.sql; outside of PGDATA
target_folder=/var/lib/postgresql/data/clickbench
target_file=$target_folder/hits.parquet

mkdir -p "$target_folder"
rm -f "$target_file" "$target_file.part"
if [ ! -f "$source_folder/.complete" ]; then
    echo "FATAL: $source_folder/.complete missing; the loading job did not provide the data" >&2
    exit 1
fi
expected=$(cut -d' ' -f1 "$source_file.sha256")

echo "Copy $source_file ($(stat -c %s "$source_file") bytes, $(cat "$source_file.rows") rows) to $target_file"
start=$(date +%s)
if ! cp "$source_file" "$target_file.part" || ! sync "$target_file.part"; then
    rm -f "$target_file.part"
    echo "FATAL: copying $source_file failed" >&2
    exit 1
fi
copied=$(date +%s)
echo "Copied in $((copied - start)) seconds"
# <SHA-256>  <file>; no pipe, so that a failure ends the script (sh -e)
hash_line=$(sha256sum "$target_file.part")
set -- $hash_line
actual=$1
echo "SHA-256 of the copy: $actual ($(($(date +%s) - copied)) seconds)"
if [ -z "$expected" ] || [ "$actual" != "$expected" ]; then
    rm -f "$target_file.part"
    echo "FATAL: SHA-256 of the copy is $actual, expected $expected" >&2
    exit 1
fi
mv "$target_file.part" "$target_file"
ls -l "$target_file"
