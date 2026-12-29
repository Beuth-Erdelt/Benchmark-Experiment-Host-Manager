-- Benchmark-Experiment-Host-Manager | experiments/clickbench/PgDuckDB/parquet
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Last post-load script, always run (also without -xii/-xis).
--          Reports the row count of the Parquet file, its size and the versions of DuckDB and
--          its extensions.

\set ON_ERROR_STOP on

-- Row count (all rows: 99,997,497)
SELECT 'hits' AS table_name, count(*) AS row_count FROM public.hits;

-- Versions
SELECT * FROM duckdb.query($$ SELECT version() AS duckdb_version $$);
SELECT * FROM duckdb.query($$ SELECT extension_name, extension_version FROM duckdb_extensions()
                              WHERE installed AND install_mode = 'REPOSITORY' $$);

-- Configuration that differs from the compiled defaults
SELECT name, setting, unit, source FROM pg_settings
WHERE source NOT IN ('default', 'override')
ORDER BY name;
