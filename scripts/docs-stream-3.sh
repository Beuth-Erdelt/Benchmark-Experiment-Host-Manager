#!/bin/bash
# Stream 3 of 3 of the test-docs-* scripts.
#
# The three streams run all test-docs-* scripts, one stream per terminal,
# about the same total run time each (from the durations of the recorded runs).
# The scripts of a stream run one after another; a failed script does not stop the stream.
#
# Every test-docs-* script belongs to exactly one stream (tests/test_docs_streams.py).
#
# Author: Patrick K. Erdelt
# Copyright (C) 2020 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.

STREAM_SCRIPTS=(
    test-docs-collector
    test-docs-mariadb
    test-docs-monetdb
    test-docs-benchbase
    test-docs-hardware
    test-docs-multitenant
    test-docs-ssb
    test-docs-doris
    test-docs-mariadbcs
    test-docs-tidb
    test-docs-clickhouse
    test-docs-db2
    test-docs-cassandra
    test-docs-scylladb
    test-docs-garnet
)

# the test-docs-* scripts use paths relative to the repository root
cd "$(dirname "$0")/.." || exit 1

for script in "${STREAM_SCRIPTS[@]}"; do
    echo "$(date +"%Y-%m-%d %H:%M:%S"): [STREAM] starting $script"
    bash "./scripts/$script.sh"
    echo "$(date +"%Y-%m-%d %H:%M:%S"): [STREAM] finished $script"
done
