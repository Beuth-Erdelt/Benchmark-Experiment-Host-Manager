-- Benchmark-Experiment-Host-Manager | experiments/clickbench/Doris
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Last post-load script, always run (also without -xii/-xis).
--          Reports row count and storage size. Doris' init scripts
--          relax no setting, so nothing is restored here.

-- Row count (all rows: 99,997,497)
SELECT 'hits' AS table_name, count(*) AS row_count FROM hits;

-- Storage per table (size of one copy, number of copies, tablets)
-- Doris updates the sizes in the background: right after a load they may still be 0
SHOW DATA;

-- Backends with their tablets and disk use
SHOW BACKENDS;
