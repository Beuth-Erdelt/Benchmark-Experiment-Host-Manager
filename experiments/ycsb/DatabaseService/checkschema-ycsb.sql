-- Benchmark-Experiment-Host-Manager | experiments/ycsb/DatabaseService
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Post-load maintenance and statistics collection for the YCSB
--          usertable on an external PostgreSQL-compatible service, as
--          ycsb/PostgreSQL/checkschema-ycsb.sql: checkpoint, vacuum and table
--          statistics, session metadata.

CHECKPOINT;

VACUUM ANALYZE usertable;

SELECT name, setting FROM pg_settings WHERE source != 'default';

SELECT relname, last_autovacuum, n_dead_tup
FROM pg_stat_user_tables
ORDER BY n_dead_tup DESC
LIMIT 10;

SELECT relname, last_analyze, n_live_tup
FROM pg_stat_user_tables
ORDER BY last_analyze NULLS FIRST;

SELECT relname, n_dead_tup, n_live_tup
FROM pg_stat_user_tables
ORDER BY n_dead_tup DESC;

SELECT current_database(), current_user, current_schema();

SHOW search_path;
