#!/bin/sh
# Benchmark-Experiment-Host-Manager | experiments/tpcds/Trino
# Authors: Patrick K. Erdelt
# Copyright (C) 2026 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.
# Purpose: Pre-benchmark reset for Trino, run before each benchmarking
#          round with -ar. Steps of the reset contract (docs/DBMS.md):
#          1 statistics, 2 persist, 3 counters.

# step 1 (statistics): n/a - collected while a table is written, again with -xis

# step 2 (persist): n/a - a commit ends after the files are in the object store
echo "nothing to persist"

# step 3 (counters): n/a - the metrics of Trino cannot be reset
