-- Benchmark-Experiment-Host-Manager | experiments/tpcds/Trino
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Last post-load script, always run (also without -xii/-xic/-xis).
--          Reports row counts and storage sizes. Trino's init scripts relax no
--          setting, so nothing is restored here.

-- Row counts per table (exact counts; for reference: inventory SF 1 = 11,745,000)
SELECT 'call_center'            AS table_name, count(*) AS row_count FROM call_center
UNION ALL SELECT 'catalog_page'          , count(*) FROM catalog_page
UNION ALL SELECT 'catalog_returns'       , count(*) FROM catalog_returns
UNION ALL SELECT 'catalog_sales'         , count(*) FROM catalog_sales
UNION ALL SELECT 'customer'              , count(*) FROM customer
UNION ALL SELECT 'customer_address'      , count(*) FROM customer_address
UNION ALL SELECT 'customer_demographics' , count(*) FROM customer_demographics
UNION ALL SELECT 'date_dim'              , count(*) FROM date_dim
UNION ALL SELECT 'dbgen_version'         , count(*) FROM dbgen_version
UNION ALL SELECT 'household_demographics', count(*) FROM household_demographics
UNION ALL SELECT 'income_band'           , count(*) FROM income_band
UNION ALL SELECT 'inventory'             , count(*) FROM inventory
UNION ALL SELECT 'item'                  , count(*) FROM item
UNION ALL SELECT 'promotion'             , count(*) FROM promotion
UNION ALL SELECT 'reason'                , count(*) FROM reason
UNION ALL SELECT 'ship_mode'             , count(*) FROM ship_mode
UNION ALL SELECT 'store'                 , count(*) FROM store
UNION ALL SELECT 'store_returns'         , count(*) FROM store_returns
UNION ALL SELECT 'store_sales'           , count(*) FROM store_sales
UNION ALL SELECT 'time_dim'              , count(*) FROM time_dim
UNION ALL SELECT 'warehouse'             , count(*) FROM warehouse
UNION ALL SELECT 'web_page'              , count(*) FROM web_page
UNION ALL SELECT 'web_returns'           , count(*) FROM web_returns
UNION ALL SELECT 'web_sales'             , count(*) FROM web_sales
UNION ALL SELECT 'web_site'              , count(*) FROM web_site;

-- Files and bytes per table in the bucket
SELECT 'call_center'            AS table_name, count(*) AS files, sum(file_size_in_bytes) AS bytes FROM "call_center$files"
UNION ALL SELECT 'catalog_page'          , count(*), sum(file_size_in_bytes) FROM "catalog_page$files"
UNION ALL SELECT 'catalog_returns'       , count(*), sum(file_size_in_bytes) FROM "catalog_returns$files"
UNION ALL SELECT 'catalog_sales'         , count(*), sum(file_size_in_bytes) FROM "catalog_sales$files"
UNION ALL SELECT 'customer'              , count(*), sum(file_size_in_bytes) FROM "customer$files"
UNION ALL SELECT 'customer_address'      , count(*), sum(file_size_in_bytes) FROM "customer_address$files"
UNION ALL SELECT 'customer_demographics' , count(*), sum(file_size_in_bytes) FROM "customer_demographics$files"
UNION ALL SELECT 'date_dim'              , count(*), sum(file_size_in_bytes) FROM "date_dim$files"
UNION ALL SELECT 'dbgen_version'         , count(*), sum(file_size_in_bytes) FROM "dbgen_version$files"
UNION ALL SELECT 'household_demographics', count(*), sum(file_size_in_bytes) FROM "household_demographics$files"
UNION ALL SELECT 'income_band'           , count(*), sum(file_size_in_bytes) FROM "income_band$files"
UNION ALL SELECT 'inventory'             , count(*), sum(file_size_in_bytes) FROM "inventory$files"
UNION ALL SELECT 'item'                  , count(*), sum(file_size_in_bytes) FROM "item$files"
UNION ALL SELECT 'promotion'             , count(*), sum(file_size_in_bytes) FROM "promotion$files"
UNION ALL SELECT 'reason'                , count(*), sum(file_size_in_bytes) FROM "reason$files"
UNION ALL SELECT 'ship_mode'             , count(*), sum(file_size_in_bytes) FROM "ship_mode$files"
UNION ALL SELECT 'store'                 , count(*), sum(file_size_in_bytes) FROM "store$files"
UNION ALL SELECT 'store_returns'         , count(*), sum(file_size_in_bytes) FROM "store_returns$files"
UNION ALL SELECT 'store_sales'           , count(*), sum(file_size_in_bytes) FROM "store_sales$files"
UNION ALL SELECT 'time_dim'              , count(*), sum(file_size_in_bytes) FROM "time_dim$files"
UNION ALL SELECT 'warehouse'             , count(*), sum(file_size_in_bytes) FROM "warehouse$files"
UNION ALL SELECT 'web_page'              , count(*), sum(file_size_in_bytes) FROM "web_page$files"
UNION ALL SELECT 'web_returns'           , count(*), sum(file_size_in_bytes) FROM "web_returns$files"
UNION ALL SELECT 'web_sales'             , count(*), sum(file_size_in_bytes) FROM "web_sales$files"
UNION ALL SELECT 'web_site'              , count(*), sum(file_size_in_bytes) FROM "web_site$files";

-- Nodes that execute queries
SELECT * FROM system.runtime.nodes;
