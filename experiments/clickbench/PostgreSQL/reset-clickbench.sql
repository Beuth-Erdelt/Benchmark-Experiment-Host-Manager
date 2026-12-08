-- Benchmark-Experiment-Host-Manager | experiments/clickbench/PostgreSQL
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Pre-benchmark reset for ClickBench on PostgreSQL, run before each
--          benchmarking round with -ar. Steps of the reset contract (docs/DBMS.md):
--          1 statistics, 2 persist, 3 counters.

\timing on

-- step 1 (statistics)
VACUUM VERBOSE ANALYZE public.hits;

-- step 2 (persist)
CHECKPOINT;

-- step 3 (counters)
SELECT pg_stat_reset();
SELECT pg_stat_reset_shared('bgwriter');
SELECT pg_stat_reset_shared('checkpointer');
SELECT pg_stat_reset_shared('io');
SELECT pg_stat_reset_shared('wal');
