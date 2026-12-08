-- Benchmark-Experiment-Host-Manager | experiments/tpch/DatabaseService
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Last post-load script, always run (also without -xii/-xic/-xis).
--          DatabaseService is an external PostgreSQL-compatible service of unknown
--          version: like tpch/PostgreSQL/checkschema-tpch.sql (checkpoint, row
--          counts, sizes, non-default configuration), without pg_stat_wal
--          (PostgreSQL 14 and later only).
--          No VACUUM/ANALYZE here: statistics are -xis (initstatistics-tpch.sql).

SHOW synchronous_commit;

-- Persist the loaded data now, not during the first queries
CHECKPOINT;

-- Row counts per table (exact counts; for reference: TPC-H lineitem SF 10 = 59,986,052)
SELECT table_schema,
       table_name,
       (xpath('/row/c/text()',
              query_to_xml(format('SELECT count(*) AS c FROM %I.%I', table_schema, table_name),
                           false, true, '')))[1]::text::bigint AS row_count
FROM information_schema.tables
WHERE table_type = 'BASE TABLE'
  AND table_schema NOT IN ('pg_catalog', 'information_schema')
ORDER BY table_schema, table_name;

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
