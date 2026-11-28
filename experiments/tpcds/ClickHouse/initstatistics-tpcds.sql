-- Benchmark-Experiment-Host-Manager | experiments/tpcds/ClickHouse
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Post-load step of -xis. ClickHouse keeps no optimizer statistics
--          to collect; the counterpart of the other DBMS' ANALYZE is to merge
--          the parts the load left behind, so the queries read one part per
--          table (partition) and the data is in its final sorted form.
--          OPTIMIZE ... FINAL waits until the merge is done.

OPTIMIZE TABLE dbgen_version FINAL;
OPTIMIZE TABLE customer_address FINAL;
OPTIMIZE TABLE customer_demographics FINAL;
OPTIMIZE TABLE date_dim FINAL;
OPTIMIZE TABLE warehouse FINAL;
OPTIMIZE TABLE ship_mode FINAL;
OPTIMIZE TABLE time_dim FINAL;
OPTIMIZE TABLE reason FINAL;
OPTIMIZE TABLE income_band FINAL;
OPTIMIZE TABLE item FINAL;
OPTIMIZE TABLE store FINAL;
OPTIMIZE TABLE call_center FINAL;
OPTIMIZE TABLE customer FINAL;
OPTIMIZE TABLE web_site FINAL;
OPTIMIZE TABLE store_returns FINAL;
OPTIMIZE TABLE household_demographics FINAL;
OPTIMIZE TABLE web_page FINAL;
OPTIMIZE TABLE promotion FINAL;
OPTIMIZE TABLE catalog_page FINAL;
OPTIMIZE TABLE inventory FINAL;
OPTIMIZE TABLE catalog_returns FINAL;
OPTIMIZE TABLE web_returns FINAL;
OPTIMIZE TABLE web_sales FINAL;
OPTIMIZE TABLE catalog_sales FINAL;
OPTIMIZE TABLE store_sales FINAL;
