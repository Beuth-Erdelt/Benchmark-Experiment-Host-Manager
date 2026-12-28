-- Benchmark-Experiment-Host-Manager | experiments/tpcds/Doris
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Post-load step of -xis: full statistics of every table of
--          TPC-DS for the cost-based optimizer. Without it Doris collects
--          statistics automatically in the background after a load (sampled for
--          large tables), so the first queries may run before they are there.
--          WITH SYNC waits until the collection is done.

ANALYZE TABLE dbgen_version WITH SYNC;
ANALYZE TABLE customer_address WITH SYNC;
ANALYZE TABLE customer_demographics WITH SYNC;
ANALYZE TABLE date_dim WITH SYNC;
ANALYZE TABLE warehouse WITH SYNC;
ANALYZE TABLE ship_mode WITH SYNC;
ANALYZE TABLE time_dim WITH SYNC;
ANALYZE TABLE reason WITH SYNC;
ANALYZE TABLE income_band WITH SYNC;
ANALYZE TABLE item WITH SYNC;
ANALYZE TABLE store WITH SYNC;
ANALYZE TABLE call_center WITH SYNC;
ANALYZE TABLE customer WITH SYNC;
ANALYZE TABLE web_site WITH SYNC;
ANALYZE TABLE store_returns WITH SYNC;
ANALYZE TABLE household_demographics WITH SYNC;
ANALYZE TABLE web_page WITH SYNC;
ANALYZE TABLE promotion WITH SYNC;
ANALYZE TABLE catalog_page WITH SYNC;
ANALYZE TABLE inventory WITH SYNC;
ANALYZE TABLE catalog_returns WITH SYNC;
ANALYZE TABLE web_returns WITH SYNC;
ANALYZE TABLE web_sales WITH SYNC;
ANALYZE TABLE catalog_sales WITH SYNC;
ANALYZE TABLE store_sales WITH SYNC;
