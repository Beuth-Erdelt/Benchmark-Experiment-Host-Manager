-- Benchmark-Experiment-Host-Manager | experiments/ssb/Doris
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Last post-load script, always run (also without -xii/-xic/-xis).
--          Reports row counts and storage sizes. Doris' init scripts
--          relax no setting, so nothing is restored here.

-- Row counts per table (exact counts; for reference: lineorder SF 10 = 59,986,052)
SELECT 'customer'  AS table_name, count(*) AS row_count FROM customer
UNION ALL SELECT 'dates'    , count(*) FROM dates
UNION ALL SELECT 'lineorder', count(*) FROM lineorder
UNION ALL SELECT 'part'     , count(*) FROM part
UNION ALL SELECT 'supplier' , count(*) FROM supplier;

-- Storage per table (size of one copy, number of copies, tablets)
-- Doris updates the sizes in the background: right after a load they may still be 0
SHOW DATA;

-- Backends with their tablets and disk use
SHOW BACKENDS;
