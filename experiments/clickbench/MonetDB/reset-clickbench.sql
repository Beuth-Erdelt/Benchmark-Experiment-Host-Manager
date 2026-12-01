-- Benchmark-Experiment-Host-Manager | experiments/clickbench/MonetDB
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Pre-benchmark reset for ClickBench on MonetDB, run before each
--          benchmarking round with -ar.

-- step 1 (statistics)
ANALYZE sys.hits;

-- step 2 (persist): n/a - no user-invokable flush of the write-ahead log

-- step 3 (counters): n/a - MonetDB has no resettable cumulative activity counters
