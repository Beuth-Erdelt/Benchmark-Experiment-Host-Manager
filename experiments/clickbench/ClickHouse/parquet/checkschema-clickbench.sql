-- Benchmark-Experiment-Host-Manager | experiments/clickbench/ClickHouse/parquet
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Last post-load script, always run. Reports the row count of the Parquet file
--          and its size.

-- Row count (all rows: 99,997,497)
SELECT 'hits' AS table_name, count() AS row_count FROM hits
FORMAT TSVWithNames;

-- File
SELECT _file AS file, intDiv(_size, 1048576) AS size_mib FROM hits LIMIT 1
FORMAT TSVWithNames;
