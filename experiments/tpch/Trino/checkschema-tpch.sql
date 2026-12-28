-- Benchmark-Experiment-Host-Manager | experiments/tpch/Trino
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Last post-load script, always run (also without -xii/-xic/-xis).
--          Reports row counts and storage sizes. Trino's init scripts relax no
--          setting, so nothing is restored here.

-- Row counts per table (exact counts; for reference: lineitem SF 10 = 59,986,052)
SELECT 'customer' AS table_name, count(*) AS row_count FROM customer
UNION ALL SELECT 'lineitem', count(*) FROM lineitem
UNION ALL SELECT 'nation'  , count(*) FROM nation
UNION ALL SELECT 'orders'  , count(*) FROM orders
UNION ALL SELECT 'part'    , count(*) FROM part
UNION ALL SELECT 'partsupp', count(*) FROM partsupp
UNION ALL SELECT 'region'  , count(*) FROM region
UNION ALL SELECT 'supplier', count(*) FROM supplier;

-- Files and bytes per table in the bucket
SELECT 'customer' AS table_name, count(*) AS files, sum(file_size_in_bytes) AS bytes FROM "customer$files"
UNION ALL SELECT 'lineitem', count(*), sum(file_size_in_bytes) FROM "lineitem$files"
UNION ALL SELECT 'nation'  , count(*), sum(file_size_in_bytes) FROM "nation$files"
UNION ALL SELECT 'orders'  , count(*), sum(file_size_in_bytes) FROM "orders$files"
UNION ALL SELECT 'part'    , count(*), sum(file_size_in_bytes) FROM "part$files"
UNION ALL SELECT 'partsupp', count(*), sum(file_size_in_bytes) FROM "partsupp$files"
UNION ALL SELECT 'region'  , count(*), sum(file_size_in_bytes) FROM "region$files"
UNION ALL SELECT 'supplier', count(*), sum(file_size_in_bytes) FROM "supplier$files";

-- Nodes that execute queries
SELECT * FROM system.runtime.nodes;
