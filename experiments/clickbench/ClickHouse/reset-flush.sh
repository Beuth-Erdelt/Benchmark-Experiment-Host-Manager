#!/bin/sh
# Benchmark-Experiment-Host-Manager | experiments/clickbench/ClickHouse
# Authors: Patrick K. Erdelt
# Copyright (C) 2026 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.
# Purpose: Pre-benchmark reset for ClickHouse, run before each benchmarking
#          round with -ar. Steps of the reset contract (docs/DBMS.md):
#          1 statistics, 2 persist, 3 counters.

# step 1 (statistics): n/a - MergeTree keeps no optimizer statistics unless they are declared per column

# step 2 (persist): hits is created with fsync_after_insert = 1 (as upstream); sync writes
# what else may still be dirty in the page cache (e.g. merged parts) to disk
sync && echo "sync done"

# step 3 (counters): n/a - system.events and the Prometheus counters cannot be reset
