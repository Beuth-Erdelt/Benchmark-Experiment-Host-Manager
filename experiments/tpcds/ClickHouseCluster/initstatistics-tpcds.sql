-- Benchmark-Experiment-Host-Manager | experiments/tpcds/ClickHouseCluster
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Post-load step of -xis on the ClickHouse cluster (all tables sharded).
--          ClickHouse keeps no optimizer statistics to collect; the counterpart
--          of the other DBMS' ANALYZE is to merge the parts the load left
--          behind. First sends the rows the Distributed tables still hold, then
--          merges the tables of the shards (<name>_local, ON CLUSTER) and the
--          replicated tables (on the coordinator; alter_sync = 2 waits until
--          every replica has merged). No timeout for the distributed DDL: a
--          merge of a large table takes longer than the default 180 s.

SET distributed_ddl_task_timeout = -1;
SET alter_sync = 2;

SYSTEM FLUSH DISTRIBUTED dbgen_version;
SYSTEM FLUSH DISTRIBUTED customer_address;
SYSTEM FLUSH DISTRIBUTED customer_demographics;
SYSTEM FLUSH DISTRIBUTED date_dim;
SYSTEM FLUSH DISTRIBUTED warehouse;
SYSTEM FLUSH DISTRIBUTED ship_mode;
SYSTEM FLUSH DISTRIBUTED time_dim;
SYSTEM FLUSH DISTRIBUTED reason;
SYSTEM FLUSH DISTRIBUTED income_band;
SYSTEM FLUSH DISTRIBUTED item;
SYSTEM FLUSH DISTRIBUTED store;
SYSTEM FLUSH DISTRIBUTED call_center;
SYSTEM FLUSH DISTRIBUTED customer;
SYSTEM FLUSH DISTRIBUTED web_site;
SYSTEM FLUSH DISTRIBUTED store_returns;
SYSTEM FLUSH DISTRIBUTED household_demographics;
SYSTEM FLUSH DISTRIBUTED web_page;
SYSTEM FLUSH DISTRIBUTED promotion;
SYSTEM FLUSH DISTRIBUTED catalog_page;
SYSTEM FLUSH DISTRIBUTED inventory;
SYSTEM FLUSH DISTRIBUTED catalog_returns;
SYSTEM FLUSH DISTRIBUTED web_returns;
SYSTEM FLUSH DISTRIBUTED web_sales;
SYSTEM FLUSH DISTRIBUTED catalog_sales;
SYSTEM FLUSH DISTRIBUTED store_sales;

OPTIMIZE TABLE dbgen_version_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE customer_address_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE customer_demographics_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE date_dim_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE warehouse_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE ship_mode_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE time_dim_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE reason_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE income_band_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE item_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE store_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE call_center_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE customer_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE web_site_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE store_returns_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE household_demographics_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE web_page_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE promotion_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE catalog_page_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE inventory_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE catalog_returns_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE web_returns_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE web_sales_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE catalog_sales_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE store_sales_local ON CLUSTER bexhoma FINAL;
