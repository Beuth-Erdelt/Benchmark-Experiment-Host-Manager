-- Benchmark-Experiment-Host-Manager | experiments/tpch/TiDB
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Pre-benchmark reset for TPC-H on TiDB, run before each benchmarking
--          round with -ar. Steps of the reset contract (docs/DBMS.md):
--          1 statistics, 2 persist, 3 counters.

-- step 1 (statistics)
ANALYZE TABLE tpch.customer;
ANALYZE TABLE tpch.lineitem;
ANALYZE TABLE tpch.nation;
ANALYZE TABLE tpch.orders;
ANALYZE TABLE tpch.part;
ANALYZE TABLE tpch.partsupp;
ANALYZE TABLE tpch.region;
ANALYZE TABLE tpch.supplier;

-- step 2 (persist): n/a - TiKV/RocksDB has no user-invokable flush in SQL

-- step 3 (counters): status counters of the TiDB server this connection reaches
FLUSH STATUS;
