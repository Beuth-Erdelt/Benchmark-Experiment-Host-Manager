-- Benchmark-Experiment-Host-Manager | experiments/clickbench/StarRocks/parquet
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Last post-load script, always run. Reports the row count of the Parquet file
--          and the definition of the table on it (it has no keys).

-- Row count (all rows: 99,997,497)
SELECT 'hits' AS table_name, count(*) AS row_count FROM hits;

-- File
SHOW CREATE TABLE hits_parquet;
