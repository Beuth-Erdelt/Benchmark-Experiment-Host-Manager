-- Benchmark-Experiment-Host-Manager | experiments/tpcds/StarRocks
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Post-load step of -xis: full statistics of every table of
--          TPC-DS for the cost-based optimizer. Without it StarRocks collects
--          statistics automatically in the background after a load (sampled for
--          large tables), so the first queries may run before they are there.
--          WITH SYNC MODE waits until the collection is done.

ANALYZE FULL TABLE dbgen_version WITH SYNC MODE;
ANALYZE FULL TABLE customer_address WITH SYNC MODE;
ANALYZE FULL TABLE customer_demographics WITH SYNC MODE;
ANALYZE FULL TABLE date_dim WITH SYNC MODE;
ANALYZE FULL TABLE warehouse WITH SYNC MODE;
ANALYZE FULL TABLE ship_mode WITH SYNC MODE;
ANALYZE FULL TABLE time_dim WITH SYNC MODE;
ANALYZE FULL TABLE reason WITH SYNC MODE;
ANALYZE FULL TABLE income_band WITH SYNC MODE;
ANALYZE FULL TABLE item WITH SYNC MODE;
ANALYZE FULL TABLE store WITH SYNC MODE;
ANALYZE FULL TABLE call_center WITH SYNC MODE;
ANALYZE FULL TABLE customer WITH SYNC MODE;
ANALYZE FULL TABLE web_site WITH SYNC MODE;
ANALYZE FULL TABLE store_returns WITH SYNC MODE;
ANALYZE FULL TABLE household_demographics WITH SYNC MODE;
ANALYZE FULL TABLE web_page WITH SYNC MODE;
ANALYZE FULL TABLE promotion WITH SYNC MODE;
ANALYZE FULL TABLE catalog_page WITH SYNC MODE;
ANALYZE FULL TABLE inventory WITH SYNC MODE;
ANALYZE FULL TABLE catalog_returns WITH SYNC MODE;
ANALYZE FULL TABLE web_returns WITH SYNC MODE;
ANALYZE FULL TABLE web_sales WITH SYNC MODE;
ANALYZE FULL TABLE catalog_sales WITH SYNC MODE;
ANALYZE FULL TABLE store_sales WITH SYNC MODE;
