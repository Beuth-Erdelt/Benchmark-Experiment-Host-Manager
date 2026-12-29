-- Benchmark-Experiment-Host-Manager | experiments/tpch/Doris
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Last post-load script, always run (also without -xii/-xic/-xis).
--          Reports row counts and storage sizes. Doris' init scripts
--          relax no setting, so nothing is restored here.

-- Row counts per table (exact counts; for reference: lineitem SF 10 = 59,986,052)
SELECT 'customer' AS table_name, count(*) AS row_count FROM customer
UNION ALL SELECT 'lineitem', count(*) FROM lineitem
UNION ALL SELECT 'nation',   count(*) FROM nation
UNION ALL SELECT 'orders',   count(*) FROM orders
UNION ALL SELECT 'part',     count(*) FROM part
UNION ALL SELECT 'partsupp', count(*) FROM partsupp
UNION ALL SELECT 'region',   count(*) FROM region
UNION ALL SELECT 'supplier', count(*) FROM supplier;

-- Storage per table (size of one copy, number of copies, tablets)
-- Doris updates the sizes in the background: right after a load they may still be 0
SHOW DATA;

-- Backends with their tablets and disk use
SHOW BACKENDS;
