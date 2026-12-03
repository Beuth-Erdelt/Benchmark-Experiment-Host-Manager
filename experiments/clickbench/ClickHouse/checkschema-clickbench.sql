-- Benchmark-Experiment-Host-Manager | experiments/clickbench/ClickHouse
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Last post-load script, always run. Reports row count and storage size.

-- Row count (all rows: 99,997,497)
SELECT 'hits' AS table_name, count() AS row_count FROM hits
FORMAT TSVWithNames;

-- Storage (active parts; a high part count means merges are still running)
SELECT table,
       sum(rows) AS rows,
       count() AS parts,
       intDiv(sum(bytes_on_disk), 1048576) AS size_mib,
       intDiv(sum(data_uncompressed_bytes), 1048576) AS uncompressed_mib
FROM system.parts
WHERE active AND database = currentDatabase()
GROUP BY table
ORDER BY size_mib DESC
FORMAT TSVWithNames;
