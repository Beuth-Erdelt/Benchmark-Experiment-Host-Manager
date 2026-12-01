-- Benchmark-Experiment-Host-Manager | experiments/clickbench/MariaDBCS
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Last post-load script, always run (also without -xii/-xis).
--          Reports row count, the sizes on disk and the configuration of the server.

-- Row count (all rows: 99,997,497)
SELECT 'hits' AS table_name, COUNT(*) AS row_count FROM clickbench.hits;

-- Sizes on disk per table
CALL columnstore_info.table_usage('clickbench', NULL);

CALL columnstore_info.total_usage();

-- Configuration that differs from the compiled defaults
SELECT VARIABLE_NAME, GLOBAL_VALUE, GLOBAL_VALUE_ORIGIN
FROM information_schema.SYSTEM_VARIABLES
WHERE GLOBAL_VALUE_ORIGIN <> 'COMPILE-TIME'
ORDER BY VARIABLE_NAME;
