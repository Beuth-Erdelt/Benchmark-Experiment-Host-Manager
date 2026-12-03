-- Benchmark-Experiment-Host-Manager | experiments/clickbench/PostgreSQL
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Last post-load script, always run (also without -xii/-xis).
--          Writes a checkpoint and reports row count, sizes and the non-default configuration.

SHOW synchronous_commit;

-- Persist the loaded data now, not during the first queries
CHECKPOINT;

-- Row count (all rows: 99,997,497)
SELECT 'hits' AS table_name, count(*) AS row_count FROM public.hits;

-- Sizes
SELECT schemaname, relname,
       pg_size_pretty(pg_table_size(relid))          AS table_size,
       pg_size_pretty(pg_indexes_size(relid))        AS indexes_size,
       pg_size_pretty(pg_total_relation_size(relid)) AS total_size
FROM pg_stat_user_tables
ORDER BY pg_total_relation_size(relid) DESC;

SELECT pg_size_pretty(pg_database_size(current_database())) AS database_size;

-- Configuration that differs from the compiled defaults
SELECT name, setting, unit, source FROM pg_settings
WHERE source NOT IN ('default', 'override')
ORDER BY name;
