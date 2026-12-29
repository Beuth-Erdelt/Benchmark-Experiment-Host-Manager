#!/bin/sh
# Benchmark-Experiment-Host-Manager | experiments/clickbench/StarRocks/parquet
# Authors: Patrick K. Erdelt
# Copyright (C) 2026 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.
# Purpose: Pre-benchmark reset for StarRocks on a Parquet file in a bucket, run before
#          each benchmarking round with -ar. Steps of the reset contract (docs/DBMS.md):
#          1 statistics, 2 persist, 3 counters.

# step 1 (statistics): n/a - there are none for a Parquet file

# step 2 (persist): n/a - the data is in the bucket and not written by the DBMS

# step 3 (counters): n/a - the Prometheus counters of frontend and backend cannot be reset
echo "nothing to reset: hits is a view on a Parquet file"
