#!/bin/bash
# Stream 2 of 3 of the test-docs-* scripts.
#
# The three streams run all test-docs-* scripts, one stream per terminal,
# about the same total run time each (from the durations of the recorded runs).
# The scripts of a stream run one after another; a failed script does not stop the stream.
# test-docs-reset and test-docs-yugabytedb are in the same stream: both install and
# delete the helm release bexhoma (YugabyteDB).
#
# Every test-docs-* script belongs to exactly one stream (tests/test_docs_streams.py).
#
# Author: Patrick K. Erdelt
# Copyright (C) 2020 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.

STREAM_SCRIPTS=(
    test-docs-mysql
    test-docs-reset
    test-docs-durability
    test-docs-clickbench
    test-docs-yugabytedb
    test-docs-ycsb
    test-docs-starrocks
    test-docs-doris
    test-docs-trino
    test-docs-databaseservice
    test-docs-orioledb
    test-docs-dragonfly
    test-docs-oracledb
    test-docs-redis
    test-docs-cases
)

# the test-docs-* scripts use paths relative to the repository root
cd "$(dirname "$0")/.." || exit 1

for script in "${STREAM_SCRIPTS[@]}"; do
    echo "$(date +"%Y-%m-%d %H:%M:%S"): [STREAM] starting $script"
    bash "./scripts/$script.sh"
    echo "$(date +"%Y-%m-%d %H:%M:%S"): [STREAM] finished $script"
done
