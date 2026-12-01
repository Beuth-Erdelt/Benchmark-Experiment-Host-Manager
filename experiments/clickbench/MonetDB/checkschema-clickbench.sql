-- Benchmark-Experiment-Host-Manager | experiments/clickbench/MonetDB
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Last post-load script, always run. Reports row count and storage size.

-- Row count (all rows: 99,997,497)
SELECT 'hits' AS table_name, COUNT(*) AS row_count FROM sys.hits;

-- Storage (columns, heaps and auxiliary structures)
SELECT s."table",
       CAST(SUM(s.columnsize + s.heapsize + s.hashes + s.imprints + s.orderidx) / 1024 / 1024 AS BIGINT) AS size_mib
FROM sys."storage" s
JOIN sys.tables t ON t.name = s."table" AND t.system = false
WHERE s."schema" = 'sys'
GROUP BY s."table"
ORDER BY size_mib DESC;
