#!/bin/sh
# Benchmark-Experiment-Host-Manager | experiments/clickbench/StarRocks
# Authors: Patrick K. Erdelt
# Copyright (C) 2026 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.
# Purpose: Pre-benchmark reset for StarRocks, run before each benchmarking
#          round with -ar. Steps of the reset contract (docs/DBMS.md):
#          1 statistics, 2 persist, 3 counters.

# step 1 (statistics): n/a - collected automatically after loads, in full with -xis

# step 2 (persist): segment files of committed loads (and compactions) may still be dirty
# in the page cache; sync writes them to disk
sync && echo "sync done"

# step 3 (counters): n/a - the Prometheus counters of frontend and backend cannot be reset
